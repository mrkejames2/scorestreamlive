import uuid
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from app.api.bowling import load
from app.auth.dependencies import require_current_user
from app.auth.security import require_same_origin_mutation
from app.database import get_session, AsyncSessionLocal
from app.services.bowling_match_service import query, hydrate
from app.services.bowling_scoring_service import score
from app.services.bowling_baker_final import baker_card
from app.services.bowling_peterson_final import peterson_card
from app.services.bowling_broadcast import room, notify
from app.sockets import sio
router=APIRouter()
templates=Jinja2Templates(directory=str(Path(__file__).resolve().parents[2]/'templates'))

async def broadcast(db,mid):
    r=(await query(db,'SELECT active_game,broadcast_mode,featured_auto,featured_slot,scoreboard_position,scoreboard_size FROM bowling_match_state WHERE match_id=:id',id=mid)).mappings().first()
    if not r: raise HTTPException(404,'Match not found')
    return dict(r)

class Broadcast(BaseModel):
    expected_version:int=Field(ge=1)
    active_game:Literal['baker1','baker2','peterson1','peterson2']
    broadcast_mode:Literal['hidden','baker_live','peterson_live','baker_summary','peterson_summary','match_summary']

@router.patch('/api/bowling/broadcast/{mid}')
async def update(mid:uuid.UUID,data:Broadcast,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request)
    row=await load(db,user,mid,True)
    if row.version!=data.expected_version: raise HTTPException(409,'Refresh and retry')
    if data.broadcast_mode not in ('hidden','match_summary') and not data.active_game.startswith(data.broadcast_mode.split('_')[0]): raise HTTPException(422,'Scene and game mismatch')
    await query(db,'UPDATE bowling_match_state SET active_game=:game,broadcast_mode=:mode WHERE match_id=:id',game=data.active_game,mode=data.broadcast_mode,id=mid)
    await query(db,'UPDATE bowling_matches SET version=version+1 WHERE id=:id',id=mid)
    await db.commit()
    await notify(mid)
    return {'ok':True}


class OverlayPreferences(BaseModel):
    expected_version: int = Field(ge=1)
    scoreboard_position: Literal['left', 'right']
    scoreboard_size: Literal['compact', 'standard']


@router.patch('/api/bowling/broadcast/{mid}/preferences')
async def update_overlay_preferences(
    mid: uuid.UUID,
    data: OverlayPreferences,
    request: Request,
    user=Depends(require_current_user),
    db=Depends(get_session)
):
    require_same_origin_mutation(request)

    row = await load(db, user, mid, True)

    if row.version != data.expected_version:
        raise HTTPException(409, 'Refresh and retry')

    await query(
        db,
        'UPDATE bowling_match_state '
        'SET scoreboard_position=:position, '
        'scoreboard_size=:size WHERE match_id=:id',
        position=data.scoreboard_position,
        size=data.scoreboard_size,
        id=mid
    )

    await query(
        db,
        'UPDATE bowling_matches '
        'SET version=version+1 WHERE id=:id',
        id=mid
    )

    await db.commit()
    await notify(mid)

    return {'ok': True}


@router.get('/api/bowling/public/{mid}')
async def public(mid:uuid.UUID,response:Response,db=Depends(get_session)):
    response.headers['Cache-Control']='no-store'
    r=(await query(db,'SELECT id,home,away,version,club_id FROM bowling_matches WHERE id=:id FOR SHARE',id=mid)).first()
    if not r: raise HTTPException(404,'Match not found')
    b=await broadcast(db,mid)
    result=dict(id=str(mid),version=r.version,**b)
    if b['broadcast_mode']=='hidden': return result
    row=await hydrate(db,r)
    t=(await query(db,'SELECT t.logo_url,t.primary_color,t.secondary_color FROM bowling_matches m JOIN bowling_teams t ON t.id=m.team_id AND t.club_id=m.club_id WHERE m.id=:id',id=mid)).mappings().first()
    from app.services.bowling_points import match_points
    result['match_points']=match_points(row.state['games'])
    if b['broadcast_mode'].endswith('_summary'):
        labels=(await query(db,'SELECT visitor_labels FROM bowling_matches WHERE id=:id',id=mid)).scalar_one()
        names=(await query(db,"SELECT g.kind,a.slot,p.name FROM bowling_assignments a JOIN bowling_games g ON g.id=a.game_id JOIN bowling_match_players p ON p.id=a.player_id AND p.match_id=g.match_id WHERE g.match_id=:id ORDER BY a.effective_frame",id=mid)).mappings().all()
        sponsors=(await query(db,"SELECT name,artwork_url FROM sponsors WHERE club_id=:cid AND is_active AND artwork_url LIKE '/api/sponsor-assets/%' AND (starts_at IS NULL OR starts_at<=now()) AND (ends_at IS NULL OR ends_at>=now()) ORDER BY display_order,name,id",cid=r.club_id)).mappings().all()
        return dict(result,home=r.home,away=r.away,branding=dict(t) if t else {},summary_names={k:[' / '.join(dict.fromkeys(n['name'] for n in names if n['kind']==k and n['slot']==i)) or 'Bowler '+str(i+1) for i in range(5)] for k in ('peterson1','peterson2')},away_names=list('ABCDE' if labels=='alpha' else '12345'),sponsors=[dict(s) for s in sponsors])
    if b['broadcast_mode']=='peterson_live':
        from app.services.bowling_presentation import featured_slot, display_total
        game=row.state['games'][b['active_game']]
        cards={
            side:[peterson_card(game,side,i) for i in range(5)]
            for side in ('home','away')
        }
        assignments=(await query(db,"SELECT a.slot,a.effective_frame,p.name FROM bowling_assignments a JOIN bowling_games g ON g.id=a.game_id JOIN bowling_match_players p ON p.id=a.player_id AND p.match_id=g.match_id WHERE g.match_id=:id AND g.kind=:kind ORDER BY a.effective_frame DESC",id=mid,kind=b['active_game'])).mappings().all()
        def label(slot,frame):
            return next((a['name'] for a in assignments if a['slot']==slot and a['effective_frame']<=frame),'Unassigned')
        labels=(await query(db,'SELECT visitor_labels FROM bowling_matches WHERE id=:id',id=mid)).scalar_one()
        slot=featured_slot(cards['home'],None if b['featured_auto'] else b['featured_slot'])
        sponsors=(await query(db,"SELECT name,artwork_url FROM sponsors WHERE club_id=:cid AND is_active AND artwork_url LIKE '/api/sponsor-assets/%' AND (starts_at IS NULL OR starts_at<=now()) AND (ends_at IS NULL OR ends_at>=now()) ORDER BY display_order,name,id",cid=r.club_id)).mappings().all()
        return dict(result,home=r.home,away=r.away,branding=dict(t) if t else {},cards=cards,featured=slot,home_names=[label(i,c['current_frame'] or 10) for i,c in enumerate(cards['home'])],frame_names=[label(slot,f) for f in range(1,11)],away_names=list('ABCDE' if labels=='alpha' else '12345'),overrides=[o if not game['rolls']['away'][i] else None for i,o in enumerate(game['opponent'])],totals={'home':sum(c['total'] for c in cards['home']),'away':display_total(cards['away'],game['opponent'])},sponsors=[dict(s) for s in sponsors])
    return dict(result,home=r.home,away=r.away,branding=dict(t) if t else {},cards={side:baker_card(row.state['games'][b['active_game']],side) for side in ('home','away')})

@router.get('/bowling/overlay/{mid}',include_in_schema=False)
async def overlay(mid:uuid.UUID,request:Request,db=Depends(get_session)):
    await broadcast(db,mid)
    return templates.TemplateResponse(request=request,name='sports/bowling_overlay_b03.html',context={'mid':str(mid)},headers={'Cache-Control':'no-store'})

@sio.on('bowling:subscribe')
async def subscribe(sid,data):
    try: mid=uuid.UUID(str(data['match_id']))
    except (ValueError,TypeError,KeyError,AttributeError): return {'status':'error'}
    async with AsyncSessionLocal() as db:
        if not (await query(db,'SELECT id FROM bowling_matches WHERE id=:id',id=mid)).first(): return {'status':'error'}
    session=await sio.get_session(sid)
    for key in ('bowling_room','game_room'):
        if session.get(key): await sio.leave_room(sid,session[key])
        session[key]=None
    session['bowling_room']=room(mid)
    await sio.enter_room(sid,room(mid))
    await sio.save_session(sid,session)
    return {'status':'ok'}
