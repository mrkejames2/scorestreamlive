"""B01 authenticated match API; normalized versioned state."""
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.dependencies import require_current_user
from app.auth.security import require_same_origin_mutation
from app.database import get_session
from app.services.bowling_scoring_service import score
from app.services.bowling_baker_final import baker_card, manual_final
from app.services.bowling_peterson_final import peterson_card
from app.services.bowling_match_service import create_match, hydrate, save_game
router=APIRouter(prefix='/api/bowling/matches',tags=['bowling'])
from app.schemas.bowling import Create, Change
def club(user):
    if not user.club_id or user.club_role not in ('DIRECTOR','MANAGER'):
        raise HTTPException(403,'Bowling B01 requires director or manager')
    return user.club_id

def view(row):
    state=row.state
    from app.services.bowling_points import match_points
    return dict(match_points=match_points(state['games']),id=str(row.id),version=row.version,**state,scorecards={g:{side:([baker_card(game,side)] if g.startswith('baker') else [peterson_card(game,side,i) for i in range(len(cards))]) for side,cards in game['rolls'].items()} for g,game in state['games'].items()})
@router.post('',status_code=201)
async def create(data:Create,request:Request,user=Depends(require_current_user),db:AsyncSession=Depends(get_session)):
    require_same_origin_mutation(request); cid=club(user); mid=uuid.uuid4()
    await create_match(db,mid,cid,data.home,data.away)
    await db.commit(); return dict(id=str(mid),version=1)
@router.get('')
async def listing(user=Depends(require_current_user),db:AsyncSession=Depends(get_session)):
    rows=await db.execute(text('SELECT id,home,away,version FROM bowling_matches WHERE club_id=:club'),dict(club=club(user)))
    return [view(await hydrate(db,r)) for r in rows]
async def load(db,user,mid,lock=False):
    row=(await db.execute(text('SELECT id,home,away,version FROM bowling_matches WHERE id=:id AND club_id=:club'+(' FOR UPDATE' if lock else '')),dict(id=mid,club=club(user)))).first()
    if row is None: raise HTTPException(404,'Bowling match not found')
    return await hydrate(db,row)
@router.get('/{mid}')
async def read(mid:uuid.UUID,user=Depends(require_current_user),db:AsyncSession=Depends(get_session)):
    return view(await load(db,user,mid))
@router.patch('/{mid}')
async def change(mid:uuid.UUID,data:Change,request:Request,user=Depends(require_current_user),db:AsyncSession=Depends(get_session)):
    require_same_origin_mutation(request); row=await load(db,user,mid,True)
    if row.version!=data.expected_version: raise HTTPException(409,'Version conflict; refresh')
    state=row.state; game=state['games'][data.game]; baker=data.game.startswith('baker')
    try:
        if data.action=='lineup':
            if any(game['rolls']['home']): raise ValueError('Lineup locked after scoring starts')
            if not data.name or not data.name.strip(): raise ValueError('Name required')
            game['lineup'][data.slot]=data.name.strip()
        elif data.action=='clear':
            if baker:
                raise ValueError(
                    'Clear bowler is only available for Peterson games'
                )

            game['rolls'][data.side][data.slot].clear()

            if data.side == 'home':
                game['home_finals'][data.slot] = None

            # Remove manual final score as well.
            # Zero is a valid final score, not an empty score.
            if data.side == 'away':
                game['opponent'][data.slot] = None

        elif data.action=='peterson_final':
            if baker or data.side != 'home':
                raise ValueError(
                    'Home manual final requires a Peterson game'
                )

            if data.pins is not None:
                if not 0 <= data.pins <= 300:
                    raise ValueError('Final score must be 0-300')

                if game['rolls']['home'][data.slot]:
                    raise ValueError(
                        'Recorded rolls exist. Clear the bowler first.'
                    )

            game['home_finals'][data.slot] = data.pins

        elif data.action=='baker_final':
            if not baker or data.slot != 0:
                raise ValueError('Baker final requires a Baker game')

            if data.pins is not None:
                if not 0 <= data.pins <= 300:
                    raise ValueError('Final score must be 0-300')

                if game['rolls'][data.side][0]:
                    raise ValueError(
                        'Recorded frame data exists. '
                        'Manual final entry is unavailable.'
                    )

            final_slot = 0 if data.side == 'home' else 1
            game['opponent'][final_slot] = data.pins

        elif data.action=='opponent':
            if baker or (data.pins is not None and not 0<=data.pins<=300): raise ValueError('Peterson final score must be 0–300')
            game['opponent'][data.slot]=data.pins
        else:
            if baker and manual_final(game,data.side) is not None:
                raise ValueError(
                    'Clear the manual final before live scoring'
                )

            if not baker:
                if peterson_card(
                    game,data.side,data.slot
                )['manual_final'] is not None:
                    raise ValueError(
                        'Clear the manual final before live scoring'
                    )

            rolls=game['rolls'][data.side][data.slot]
            if not baker and data.side == 'home' and data.action in ('undo','correct'):
                # Reject edits that move already attributed rolls across a substitution boundary.
                before=score(rolls)
                from app.services.bowling_match_service import query
                boundaries=(await query(db,"SELECT a.effective_frame FROM bowling_assignments a JOIN bowling_games g ON g.id=a.game_id WHERE g.match_id=:mid AND g.kind=:kind AND a.slot=:slot AND a.effective_frame>1",mid=mid,kind=data.game,slot=data.slot)).scalars().all()
            if data.action=='frame':
                from app.services.bowling_rotation import replace_frame
                if data.frame is None or data.balls is None: raise ValueError('Frame and balls required')
                rolls[:]=replace_frame(rolls,data.frame,data.balls)
            elif data.action=='roll': rolls.append(data.pins)
            elif data.action=='undo': rolls.pop()
            elif data.action=='correct':
                if data.index is None or not 0<=data.index<len(rolls): raise ValueError('Invalid roll index')
                rolls[data.index]=data.pins
            after=score(rolls)
            if not baker and data.side == 'home' and data.action in ('undo','correct'):
                for boundary in boundaries:
                    def offset(card): return sum(len(f['balls']) for f in card['frames'] if f['frame']<boundary)
                    if offset(before)!=offset(after): raise ValueError('Correction crosses a substitution boundary')
    except (ValueError,IndexError) as exc: raise HTTPException(422,str(exc)) from exc
    await save_game(db,mid,data.game,game)
    await db.commit()
    from app.services.bowling_broadcast import notify
    await notify(mid)
    return view(await load(db,user,mid))
