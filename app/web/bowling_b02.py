"""B02 local bowling workspace; B01 remains the scoring authority."""
import uuid
from pathlib import Path
from fastapi import (
    APIRouter, Depends, Request, HTTPException,
    File, UploadFile
)
from app.services.team_logo_storage import (
    TeamLogoTooLargeError,
    TeamLogoUnsupportedTypeError,
    save_team_logo,
    delete_filename,
    filename_from_logo_url,
)
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from typing import Literal
from app.api.bowling import club, load, view
from app.auth.dependencies import require_current_user
from app.auth.security import require_same_origin_mutation
from app.database import get_session
from app.services.bowling_match_service import query, create_match
router=APIRouter()
templates=Jinja2Templates(directory=str(Path(__file__).resolve().parents[2]/'templates'))
class Team(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    short_name:str=Field(default='',max_length=30)
    logo_url:str|None=Field(default=None,max_length=500)
    primary_color:str|None=Field(default=None,pattern=r'^#[0-9a-fA-F]{6}$')
    secondary_color:str|None=Field(default=None,pattern=r'^#[0-9a-fA-F]{6}$')
class Player(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    active:bool=True
    default_slot:int|None=Field(default=None,ge=0,le=4)
class Match(BaseModel):
    team_id:uuid.UUID
    away:str=Field(min_length=1,max_length=100)
    visitor_labels:Literal['numeric','alpha']='numeric'
class Assignment(BaseModel):
    expected_version:int
    game:Literal['baker1','baker2','peterson1','peterson2']
    slot:int=Field(ge=0,le=4)
    player_id:uuid.UUID
async def team_row(db,cid,tid,lock=False):
    r=(await query(db,'SELECT * FROM bowling_teams WHERE id=:id AND club_id=:cid'+(' FOR UPDATE' if lock else ''),id=tid,cid=cid)).mappings().first()
    if not r: raise HTTPException(404,'Team not found')
    return dict(r)
@router.get('/bowling/games',include_in_schema=False)
async def page(request:Request,user=Depends(require_current_user)):
    club(user)
    return templates.TemplateResponse(request=request,name='sports/bowling_b02.html',context={})
@router.get('/api/bowling/teams')
async def teams(user=Depends(require_current_user),db=Depends(get_session)):
    rows=(await query(db,'SELECT * FROM bowling_teams WHERE club_id=:cid ORDER BY name',cid=club(user))).mappings().all()
    return [dict(r,players=[dict(p) for p in (await query(db,'SELECT * FROM bowling_players WHERE team_id=:id ORDER BY name',id=r['id'])).mappings().all()]) for r in rows]
@router.post('/api/bowling/teams',status_code=201)
async def add_team(data:Team,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request); tid=uuid.uuid4()
    await query(db,'INSERT INTO bowling_teams (id,club_id,name,short_name,logo_url,primary_color,secondary_color) VALUES (:id,:cid,:name,:short_name,:logo_url,:primary_color,:secondary_color)',id=tid,cid=club(user),**data.model_dump()); await db.commit(); return {'id':tid}
@router.put('/api/bowling/teams/{tid}')
async def edit_team(tid:uuid.UUID,data:Team,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request); await team_row(db,club(user),tid,True)
    await query(db,'UPDATE bowling_teams SET name=:name,short_name=:short_name,logo_url=:logo_url,primary_color=:primary_color,secondary_color=:secondary_color WHERE id=:id',id=tid,**data.model_dump()); await db.commit(); return {'id':tid}
@router.post('/api/bowling/teams/{tid}/players',status_code=201)
@router.put('/api/bowling/teams/{tid}/players/{pid}')
async def player(tid:uuid.UUID,data:Player,request:Request,pid:uuid.UUID|None=None,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request); await team_row(db,club(user),tid,True)
    if pid and not (await query(db,'SELECT id FROM bowling_players WHERE id=:id AND team_id=:tid',id=pid,tid=tid)).first(): raise HTTPException(404,'Player not found')
    if not data.active: data.default_slot=None
    if data.default_slot is not None: await query(db,'UPDATE bowling_players SET default_slot=NULL WHERE team_id=:tid AND default_slot=:slot',tid=tid,slot=data.default_slot)
    if pid: await query(db,'UPDATE bowling_players SET name=:name,active=:active,default_slot=:default_slot WHERE id=:id',id=pid,**data.model_dump())
    else:
        pid=uuid.uuid4(); await query(db,'INSERT INTO bowling_players (id,team_id,name,active,default_slot) VALUES (:id,:tid,:name,:active,:default_slot)',id=pid,tid=tid,**data.model_dump())
    await db.commit(); return {'id':pid}
@router.post('/api/bowling/setup',status_code=201)
async def setup(data:Match,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request); cid=club(user); t=await team_row(db,cid,data.team_id,True); mid=uuid.uuid4()
    await create_match(db,mid,cid,t['name'],data.away)
    await query(db,'UPDATE bowling_matches SET team_id=:tid,visitor_labels=:labels WHERE id=:id',tid=data.team_id,labels=data.visitor_labels,id=mid)
    for p in (await query(db,'SELECT * FROM bowling_players WHERE team_id=:tid AND active',tid=data.team_id)).mappings().all():
        pid=uuid.uuid4(); await query(db,'INSERT INTO bowling_match_players VALUES (:id,:mid,:name)',id=pid,mid=mid,name=p['name'])
    await db.commit(); return {'id':mid}
@router.get('/api/bowling/setup/{mid}')
async def details(mid:uuid.UUID,user=Depends(require_current_user),db=Depends(get_session)):
    row=await load(db,user,mid,True)
    labels=(await query(db,'SELECT visitor_labels FROM bowling_matches WHERE id=:id',id=mid)).scalar_one()
    players=(await query(db,'SELECT id,name FROM bowling_match_players WHERE match_id=:id ORDER BY name',id=mid)).mappings().all()
    assignments=(await query(db,'SELECT g.kind,a.slot,a.effective_frame,a.player_id FROM bowling_assignments a JOIN bowling_games g ON g.id=a.game_id WHERE g.match_id=:id ORDER BY a.effective_frame',id=mid)).mappings().all()
    from app.web.bowling_b03 import broadcast
    featured=(await query(db,'SELECT featured_slot FROM bowling_match_state WHERE match_id=:id',id=mid)).scalar_one()
    return dict(view(row),featured_slot=featured,broadcast=await broadcast(db,mid),visitor_labels=labels,players=[dict(p) for p in players],assignments=[dict(a) for a in assignments])
@router.post('/api/bowling/setup/{mid}/assignment')
async def assign(mid:uuid.UUID,data:Assignment,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request); row=await load(db,user,mid,True)
    if row.version!=data.expected_version: raise HTTPException(409,'Refresh and retry')
    if not (await query(db,'SELECT id FROM bowling_match_players WHERE id=:id AND match_id=:mid',id=data.player_id,mid=mid)).first(): raise HTTPException(404,'Player not in match')
    from app.services.bowling_scoring_service import score
    baker=data.game.startswith('baker')
    cards=row.state['games'][data.game]['rolls']['home']
    from app.services.bowling_baker_final import baker_card
    from app.services.bowling_peterson_final import peterson_card

    game = row.state['games'][data.game]

    s = (
        baker_card(game,'home') if baker
        else peterson_card(game,'home',data.slot)
    )

    frame=s['current_frame']
    if frame is None: raise HTTPException(422,'Game complete')
    if baker:
        if s['frames'][-1]['balls']: frame+=1
    else:
        from app.services.bowling_peterson import assignment_frame
        try: frame=assignment_frame(s)
        except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    if frame>10: raise HTTPException(422,'No remaining frames')
    gid=(await query(db,'SELECT id FROM bowling_games WHERE match_id=:mid AND kind=:kind',mid=mid,kind=data.game)).scalar_one()
    existing=(await query(db,'SELECT DISTINCT ON (slot) slot,player_id FROM bowling_assignments WHERE game_id=:id AND effective_frame<=:frame ORDER BY slot,effective_frame DESC',id=gid,frame=frame)).mappings().all()
    if not baker:
        # Compare each other position at its own current frame, not this slot's frame.
        all_rows=(await query(db,'SELECT slot,effective_frame,player_id FROM bowling_assignments WHERE game_id=:id ORDER BY effective_frame DESC',id=gid)).mappings().all()
        existing=[]
        for slot,rolls in enumerate(cards):
            other=score(rolls)
            if other['complete']: continue
            a=next((a for a in all_rows if a['slot']==slot and a['effective_frame']<=other['current_frame']),None)
            if a: existing.append(a)
    if any(a['slot']!=data.slot and a['player_id']==data.player_id for a in existing): raise HTTPException(422,'Player already in lineup')
    await query(db,'INSERT INTO bowling_assignments VALUES (:id,:slot,:frame,:pid) ON CONFLICT(game_id,slot,effective_frame) DO UPDATE SET player_id=excluded.player_id',id=gid,slot=data.slot,frame=frame,pid=data.player_id)
    await query(db,'UPDATE bowling_matches SET version=version+1 WHERE id=:id',id=mid); await db.commit()
    from app.services.bowling_broadcast import notify
    await notify(mid)
    return {'ok':True}



# B08-A: Independent starting lineups

class StartingLineup(BaseModel):
    expected_version: int = Field(ge=1)
    game: Literal['baker1','baker2','peterson1','peterson2']
    players: list[uuid.UUID | None] = Field(
        min_length=5, max_length=5
    )


def starting_lineup_locked(game):
    return (
        any(
            rolls
            for cards in game['rolls'].values()
            for rolls in cards
        )
        or any(
            value is not None
            for value in game.get('opponent', [])
        )
        or any(
            value is not None
            for value in game.get('home_finals', [])
        )
    )


@router.put('/api/bowling/setup/{mid}/lineup')
async def save_starting_lineup(
    mid: uuid.UUID,
    data: StartingLineup,
    request: Request,
    user=Depends(require_current_user),
    db=Depends(get_session),
):
    require_same_origin_mutation(request)
    row = await load(db, user, mid, True)

    if row.version != data.expected_version:
        raise HTTPException(409, 'Refresh and retry')

    game = row.state['games'][data.game]

    if starting_lineup_locked(game):
        raise HTTPException(
            422,
            'Scoring has started. Use substitutions instead.'
        )

    selected = [
        pid for pid in data.players if pid is not None
    ]

    if len(selected) != len(set(selected)):
        raise HTTPException(
            422, 'A bowler cannot occupy multiple positions'
        )

    allowed = set((
        await query(
            db,
            'SELECT id FROM bowling_match_players '
            'WHERE match_id=:mid',
            mid=mid
        )
    ).scalars().all())

    if not set(selected).issubset(allowed):
        raise HTTPException(404, 'Player not in match')

    gid = (
        await query(
            db,
            'SELECT id FROM bowling_games '
            'WHERE match_id=:mid AND kind=:kind',
            mid=mid,
            kind=data.game
        )
    ).scalar_one()

    history = (
        await query(
            db,
            'SELECT COUNT(*) FROM bowling_assignments '
            'WHERE game_id=:id AND effective_frame>1',
            id=gid
        )
    ).scalar_one()

    if history:
        raise HTTPException(
            422, 'Substitution history must be preserved'
        )

    await query(
        db,
        'DELETE FROM bowling_assignments '
        'WHERE game_id=:id AND effective_frame=1',
        id=gid
    )

    for slot, pid in enumerate(data.players):
        if pid is not None:
            await query(
                db,
                'INSERT INTO bowling_assignments '
                '(game_id,slot,effective_frame,player_id) '
                'VALUES (:id,:slot,1,:pid)',
                id=gid,
                slot=slot,
                pid=pid
            )

    await query(
        db,
        'UPDATE bowling_matches SET version=version+1 '
        'WHERE id=:id',
        id=mid
    )

    await db.commit()

    from app.services.bowling_broadcast import notify
    await notify(mid)

    return {'ok': True}


class Featured(BaseModel):
    expected_version:int=Field(ge=1)
    slot:int|None=Field(default=None,ge=0,le=4)

@router.patch('/api/bowling/setup/{mid}/featured')
async def featured(mid:uuid.UUID,data:Featured,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request)
    row=await load(db,user,mid,True)
    if row.version!=data.expected_version: raise HTTPException(409,'Refresh and retry')
    await query(db,'UPDATE bowling_match_state SET featured_slot=COALESCE(:slot,featured_slot),featured_auto=:auto WHERE match_id=:id',slot=data.slot,auto=data.slot is None,id=mid)
    await query(db,'UPDATE bowling_matches SET version=version+1 WHERE id=:id',id=mid)
    await db.commit()
    from app.services.bowling_broadcast import notify
    await notify(mid)
    return {'ok':True}

# B02-HF2: Bowling team logo upload

@router.post('/api/bowling/teams/{tid}/logo')
async def upload_bowling_logo(
    tid: uuid.UUID,
    request: Request,
    logo: UploadFile = File(...),
    user=Depends(require_current_user),
    db=Depends(get_session),
):
    require_same_origin_mutation(request)
    team = await team_row(db, club(user), tid, True)

    previous = filename_from_logo_url(team['logo_url'])
    new_filename = None

    try:
        new_filename = await save_team_logo(
            team_id=tid,
            upload=logo,
        )
    except TeamLogoTooLargeError as exc:
        raise HTTPException(413, str(exc)) from exc
    except TeamLogoUnsupportedTypeError as exc:
        raise HTTPException(415, str(exc)) from exc
    finally:
        await logo.close()

    logo_url = f"/api/team-logos/{new_filename}"

    try:
        await query(
            db,
            "UPDATE bowling_teams "
            "SET logo_url=:url WHERE id=:id",
            url=logo_url,
            id=tid,
        )
        await db.commit()
    except Exception:
        await db.rollback()
        delete_filename(new_filename)
        raise

    # Retain previous files for now.
    # Historical overlays or manually reused URLs may
    # still reference them.

    return {
        "id": str(tid),
        "logo_url": logo_url,
    }


@router.delete('/api/bowling/teams/{tid}/logo')
async def remove_bowling_logo(
    tid: uuid.UUID,
    request: Request,
    user=Depends(require_current_user),
    db=Depends(get_session),
):
    require_same_origin_mutation(request)
    await team_row(db, club(user), tid, True)

    await query(
        db,
        "UPDATE bowling_teams "
        "SET logo_url=NULL WHERE id=:id",
        id=tid,
    )
    await db.commit()

    return {
        "id": str(tid),
        "logo_url": None,
    }
