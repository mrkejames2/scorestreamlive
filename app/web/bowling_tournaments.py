"""B10-A: authenticated, club-scoped tournament setup and resume."""
import uuid
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from app.api.bowling import club
from app.auth.dependencies import require_current_user
from app.auth.security import require_same_origin_mutation
from app.database import get_session
from app.services.bowling_match_service import query
from app.web.bowling_b02 import team_row, templates
router=APIRouter()

class CreateTournament(BaseModel):
    name: str=Field(min_length=1,max_length=120)
    team_id: uuid.UUID
    event_date: date
    format: Literal['bakers_dozen']='bakers_dozen'
    players: list[uuid.UUID]=Field(min_length=5,max_length=7)

async def tournament_row(db,user,tid,lock=False):
    row=(await query(db,'SELECT * FROM bowling_tournaments WHERE id=:id AND club_id=:cid'+(' FOR UPDATE' if lock else ''),id=tid,cid=club(user))).mappings().first()
    if row is None: raise HTTPException(404,'Tournament not found')
    return dict(row)

@router.get('/bowling/tournaments',include_in_schema=False)
async def workspace(request:Request,user=Depends(require_current_user)):
    club(user)
    return templates.TemplateResponse(request=request,name='sports/bowling_tournaments.html',context={})

@router.get('/bowling/tournaments/{tid}',include_in_schema=False)
async def resume(tid:uuid.UUID,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    await tournament_row(db,user,tid)
    return templates.TemplateResponse(request=request,name='sports/bowling_tournaments.html',context={})

@router.get('/api/bowling/tournaments')
async def listing(user=Depends(require_current_user),db=Depends(get_session)):
    return [dict(r) for r in (await query(db,'SELECT * FROM bowling_tournaments WHERE club_id=:cid ORDER BY event_date DESC,created_at DESC',cid=club(user))).mappings().all()]

@router.post('/api/bowling/tournaments',status_code=201)
async def create(data:CreateTournament,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request)
    cid=club(user)
    team=await team_row(db,cid,data.team_id,True)
    name=data.name.strip()
    if not name or len(set(data.players))!=len(data.players): raise HTTPException(422,'Name and unique roster required')
    roster={r.id:r.name for r in (await query(db,'SELECT id,name FROM bowling_players WHERE team_id=:id AND active',id=data.team_id)).all()}
    if not set(data.players).issubset(roster): raise HTTPException(422,'Select active players from this team')
    tid=uuid.uuid4()
    await query(db,"INSERT INTO bowling_tournaments (id,club_id,team_id,name,home,event_date,format,qualifying_games,win_bonus,tie_bonus,qualifying_cut) VALUES (:id,:cid,:team,:name,:home,:day,'bakers_dozen',13,20,10,12)",id=tid,cid=cid,team=data.team_id,name=name,home=team['name'],day=data.event_date)
    for pid in data.players:
        await query(db,'INSERT INTO bowling_tournament_players (id,tournament_id,name) VALUES (:id,:tid,:name)',id=uuid.uuid4(),tid=tid,name=roster[pid])
    first=None
    for n in range(1,14):
        gid=uuid.uuid4()
        await query(db,"INSERT INTO bowling_tournament_games (id,tournament_id,stage,number) VALUES (:id,:tid,'qualifying',:n)",id=gid,tid=tid,n=n)
        if first is None: first=gid
    await query(db,'INSERT INTO bowling_tournament_state (tournament_id,active_game) VALUES (:tid,:gid)',tid=tid,gid=first)
    await db.commit()
    return {'id':tid,'version':1}

@router.get('/api/bowling/tournaments/{tid}')
async def details(tid:uuid.UUID,user=Depends(require_current_user),db=Depends(get_session)):
    row=await tournament_row(db,user,tid,True)
    row['players']=[dict(r) for r in (await query(db,'SELECT id,name FROM bowling_tournament_players WHERE tournament_id=:id ORDER BY name,id',id=tid)).mappings().all()]
    row['games']=[dict(r) for r in (await query(db,'SELECT * FROM bowling_tournament_games WHERE tournament_id=:id ORDER BY CASE stage WHEN \'qualifying\' THEN 0 WHEN \'quarterfinal\' THEN 1 WHEN \'semifinal\' THEN 2 WHEN \'stepladder\' THEN 3 ELSE 4 END,number',id=tid)).mappings().all()]
    row['games']=[await game_data(db,g) for g in row['games']]
    row['rounds']=round_totals(row['games'])
    row['totals']=totals(row['games'],row['win_bonus'],row['tie_bonus'])
    row['state']=dict((await query(db,'SELECT * FROM bowling_tournament_state WHERE tournament_id=:id',id=tid)).mappings().one())
    return row

from pydantic import StrictInt
from app.services.bowling_tournament_scoring import card, totals, lineup_at
from app.services.bowling_rotation import replace_frame

class TournamentChange(BaseModel):
    opponent_name: str|None=Field(
        default=None,max_length=100
    )
    expected_version: int=Field(ge=1)
    game_id: uuid.UUID
    action: Literal['lineup','substitute','roll','undo','frame','final','outcome','active','standing','broadcast','opponent','opponent_roll','opponent_undo','opponent_frame','opponent_final']
    players: list[uuid.UUID]=Field(default_factory=list,max_length=5)
    player_id: uuid.UUID|None=None
    slot: int|None=Field(default=None,ge=0,le=4)
    pins: StrictInt|None=None
    frame: int|None=Field(default=None,ge=1,le=10)
    balls: list[StrictInt]|None=Field(default=None,max_length=3)
    outcome: Literal['win','loss','tie']|None=None
    broadcast_mode: Literal['hidden','live','summary']|None=None
    standing: int|None=Field(default=None,ge=1)

async def game_data(db,g):
    g=dict(g)
    g['rolls']=(await query(db,'SELECT pins FROM bowling_tournament_rolls WHERE game_id=:id ORDER BY position',id=g['id'])).scalars().all()
    g['assignments']=[dict(a) for a in (await query(db,'SELECT slot,effective_frame,player_id FROM bowling_tournament_assignments WHERE game_id=:id ORDER BY effective_frame,slot',id=g['id'])).mappings().all()]
    g['card']=card(g['rolls'],g['manual_final'])
    g['opponent_rolls']=(await query(
        db,
        'SELECT pins FROM bowling_tournament_opponent_rolls '
        'WHERE game_id=:id ORDER BY position',
        id=g['id']
    )).scalars().all()
    g['opponent_card']=card(
        g['opponent_rolls'],g['opponent_final']
    )
    if g['card']['complete'] and g['opponent_card']['complete']:
        h=g['card']['total']
        v=g['opponent_card']['total']
        g['outcome']='win' if h>v else 'loss' if h<v else 'tie'
    return g

@router.patch('/api/bowling/tournaments/{tid}')
async def change(tid:uuid.UUID,data:TournamentChange,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request)
    t=await tournament_row(db,user,tid,True)
    if t['version']!=data.expected_version: raise HTTPException(409,'Version conflict; refresh')
    gid=data.game_id
    row=(await query(db,'SELECT * FROM bowling_tournament_games WHERE id=:id AND tournament_id=:tid',id=gid,tid=tid)).mappings().first()
    if row is None: raise HTTPException(404,'Game not found')
    g=await game_data(db,row); s=g['card']; rolls=list(g['rolls']); a=g['assignments']; action=data.action
    state=(await query(db,'SELECT * FROM bowling_tournament_state WHERE tournament_id=:id',id=tid)).mappings().one()
    if action in ('lineup','substitute','roll','undo','frame','final','outcome','opponent','opponent_roll','opponent_undo','opponent_frame','opponent_final') and (state['finished'] or g['stage'] in state['round_results']): raise HTTPException(422,'Official round closed; scoring locked')
    allowed=set((await query(db,'SELECT id FROM bowling_tournament_players WHERE tournament_id=:id',id=tid)).scalars().all())
    try:
        if action=='lineup':
            if rolls or g['manual_final'] is not None or any(x['effective_frame']>1 for x in a): raise ValueError('Starting lineup locked')
            if len(data.players)!=5 or len(set(data.players))!=5 or not set(data.players)<=allowed: raise ValueError('Select five distinct roster bowlers')
            await query(db,'DELETE FROM bowling_tournament_assignments WHERE game_id=:id',id=gid)
            for slot,pid in enumerate(data.players):
                await query(db,'INSERT INTO bowling_tournament_assignments VALUES (:tid,:gid,:slot,1,:pid)',tid=tid,gid=gid,slot=slot,pid=pid)
        elif action=='substitute':
            frame=s['current_frame']
            if not rolls or frame is None or s['frames'][-1]['balls']: raise ValueError('Substitute only between frames after scoring starts')
            if data.slot is None or data.player_id not in allowed: raise ValueError('Select a roster bowler and slot')
            current=lineup_at(a,frame)
            if data.player_id in current or None in current: raise ValueError('Select a reserve bowler')
            if sum(x['effective_frame']>1 for x in a)>=2: raise ValueError('Two substitutions already used')
            if any(x['slot']==data.slot and x['effective_frame']==frame for x in a): raise ValueError('Position already changed at this boundary')
            await query(db,'INSERT INTO bowling_tournament_assignments VALUES (:tid,:gid,:slot,:frame,:pid)',tid=tid,gid=gid,slot=data.slot,frame=frame,pid=data.player_id)
        elif action in ('roll','undo','frame'):
            if g['manual_final'] is not None: raise ValueError('Clear manual final first')
            if action=='roll':
                if None in lineup_at(a,s['current_frame'] or 10): raise ValueError('Save starting lineup first')
                rolls.append(data.pins)
            elif action=='undo':
                if not rolls: raise ValueError('No rolls to undo')
                rolls.pop()
            else:
                if data.frame is None or data.balls is None: raise ValueError('Frame and balls required')
                rolls=replace_frame(rolls,data.frame,data.balls)
            after=card(rolls,None)
            for boundary in {x['effective_frame'] for x in a if x['effective_frame']>1}:
                def offset(c): return sum(len(f['balls']) for f in c['frames'] if f['frame']<boundary)
                if offset(s)!=offset(after) or (after['current_frame'] is not None and after['current_frame']<boundary): raise ValueError('Correction crosses substitution boundary')
            await query(db,'DELETE FROM bowling_tournament_rolls WHERE game_id=:id',id=gid)
            for pos,pins in enumerate(rolls): await query(db,'INSERT INTO bowling_tournament_rolls VALUES (:id,:pos,:pins)',id=gid,pos=pos,pins=pins)
            await query(db,'UPDATE bowling_tournament_games SET outcome=NULL WHERE id=:id',id=gid)
        elif action=='final':
            if rolls: raise ValueError('Recorded rolls exist; use frame correction')
            if data.pins is not None and not 0<=data.pins<=300: raise ValueError('Final must be 0–300')
            await query(db,'UPDATE bowling_tournament_games SET manual_final=:pins,outcome=NULL WHERE id=:id',pins=data.pins,id=gid)
        elif action=='outcome':
            if not s['complete']: raise ValueError('Complete score first')
            await query(db,'UPDATE bowling_tournament_games SET outcome=:outcome WHERE id=:id',outcome=data.outcome,id=gid)
        elif action=='opponent':
            opponent=(data.opponent_name or '').strip() or None
            if g['stage']=='qualifying':
                await query(
                    db,
                    'UPDATE bowling_tournament_games '
                    'SET opponent=:name WHERE id=:id',
                    name=opponent,id=gid
                )
            else:
                await query(
                    db,
                    'UPDATE bowling_tournament_games '
                    'SET opponent=:name '
                    'WHERE tournament_id=:tid AND stage=:stage',
                    name=opponent,tid=tid,stage=g['stage']
                )

        elif action in (
            'opponent_roll','opponent_undo','opponent_frame'
        ):
            if g['opponent_final'] is not None:
                raise ValueError('Clear opponent manual final first')

            opponent_rolls=list(g['opponent_rolls'])

            if action=='opponent_roll':
                opponent_rolls.append(data.pins)
            elif action=='opponent_undo':
                if not opponent_rolls:
                    raise ValueError('No opponent rolls to undo')
                opponent_rolls.pop()
            else:
                if data.frame is None or data.balls is None:
                    raise ValueError('Frame and balls required')
                opponent_rolls=replace_frame(
                    opponent_rolls,data.frame,data.balls
                )

            card(opponent_rolls,None)

            await query(
                db,
                'DELETE FROM bowling_tournament_opponent_rolls '
                'WHERE game_id=:id',id=gid
            )

            for pos,pins in enumerate(opponent_rolls):
                await query(
                    db,
                    'INSERT INTO bowling_tournament_opponent_rolls '
                    '(game_id,position,pins) VALUES (:id,:pos,:pins)',
                    id=gid,pos=pos,pins=pins
                )

            await query(
                db,
                'UPDATE bowling_tournament_games '
                'SET outcome=NULL WHERE id=:id',id=gid
            )

        elif action=='opponent_final':
            if g['opponent_rolls']:
                raise ValueError(
                    'Opponent rolls exist; use frame correction'
                )
            if data.pins is not None and not 0<=data.pins<=300:
                raise ValueError('Final must be 0–300')

            await query(
                db,
                'UPDATE bowling_tournament_games '
                'SET opponent_final=:pins,outcome=NULL WHERE id=:id',
                pins=data.pins,id=gid
            )

        elif action=='active':
            await query(db,'UPDATE bowling_tournament_state SET active_game=:gid WHERE tournament_id=:tid',gid=gid,tid=tid)
        elif action=='broadcast':
            if data.broadcast_mode is None: raise ValueError('Broadcast mode required')
            await query(db,'UPDATE bowling_tournament_state SET broadcast_mode=:mode WHERE tournament_id=:tid',mode=data.broadcast_mode,tid=tid)
        elif action=='standing':
            await query(db,'UPDATE bowling_tournament_state SET standing=:standing WHERE tournament_id=:tid',standing=data.standing,tid=tid)
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc

    if action in (
        'roll','undo','frame','final','outcome',
        'opponent_roll','opponent_undo',
        'opponent_frame','opponent_final'
    ):
        updated=(await query(
            db,
            'SELECT * FROM bowling_tournament_games WHERE id=:id',
            id=gid
        )).mappings().one()
        updated=await game_data(db,updated)

        if (
            updated['card']['complete']
            and updated['opponent_card']['complete']
        ):
            await query(
                db,
                'UPDATE bowling_tournament_games '
                'SET outcome=:outcome WHERE id=:id',
                outcome=updated['outcome'],id=gid
            )

    await query(db,'UPDATE bowling_tournaments SET version=version+1 WHERE id=:id',id=tid)
    await db.commit()
    return {'ok':True}


@router.get('/bowling/tournaments/overlay/{tid}',include_in_schema=False)
async def tournament_overlay(tid:uuid.UUID,request:Request,db=Depends(get_session)):
    if not (await query(db,'SELECT id FROM bowling_tournaments WHERE id=:id',id=tid)).first(): raise HTTPException(404,'Tournament not found')
    return templates.TemplateResponse(request=request,name='sports/bowling_tournament_overlay.html',context={'tid':str(tid)},headers={'Cache-Control':'no-store'})

@router.get('/api/bowling/tournaments/public/{tid}')
async def tournament_public(tid:uuid.UUID,response:Response,db=Depends(get_session)):
    response.headers['Cache-Control']='no-store'
    t=(await query(db,'SELECT * FROM bowling_tournaments WHERE id=:id FOR SHARE',id=tid)).mappings().first()
    if t is None: raise HTTPException(404,'Tournament not found')
    state=(await query(db,'SELECT * FROM bowling_tournament_state WHERE tournament_id=:id',id=tid)).mappings().one()
    result=dict(version=t['version'],mode=state['broadcast_mode'])
    if result['mode']=='hidden': return result
    games=[await game_data(db,g) for g in (await query(db,'SELECT * FROM bowling_tournament_games WHERE tournament_id=:id ORDER BY CASE stage WHEN \'qualifying\' THEN 0 WHEN \'quarterfinal\' THEN 1 WHEN \'semifinal\' THEN 2 WHEN \'stepladder\' THEN 3 ELSE 4 END,number',id=tid)).mappings().all()]
    active=next(g for g in games if g['id']==state['active_game'])
    # B10-C-HF1: resolve only the current bowler.
    current_bowler = None
    current_frame = active['card']['current_frame']

    if (
        result['mode'] == 'live'
        and not active['card']['complete']
        and current_frame is not None
    ):
        slot = (current_frame - 1) % 5
        lineup = lineup_at(
            active['assignments'],
            current_frame
        )
        player_id = lineup[slot]

        if player_id is not None:
            current_bowler = (
                await query(
                    db,
                    'SELECT name '
                    'FROM bowling_tournament_players '
                    'WHERE id=:pid AND tournament_id=:tid',
                    pid=player_id,
                    tid=tid
                )
            ).scalar_one_or_none()

    branding=(await query(db,'SELECT logo_url,primary_color,secondary_color FROM bowling_teams WHERE id=:id AND club_id=:cid',id=t['team_id'],cid=t['club_id'])).mappings().first()
    sponsors=(await query(db,"SELECT name,artwork_url FROM sponsors WHERE club_id=:cid AND is_active AND artwork_url LIKE '/api/sponsor-assets/%' AND (starts_at IS NULL OR starts_at<=now()) AND (ends_at IS NULL OR ends_at>=now()) ORDER BY display_order,name,id",cid=t['club_id'])).mappings().all()
    return dict(result,name=t['name'],home=t['home'],qualifying_games=t['qualifying_games'],qualifying_cut=t['qualifying_cut'],standing=state['standing'],rounds=round_totals(games),round_results=state['round_results'],seed=state['seed'],finished=state['finished'],totals=totals(games,t['win_bonus'],t['tie_bonus']),branding=dict(branding or {}),sponsors=[dict(x) for x in sponsors],active=dict(stage=active['stage'],number=active['number'],card=active['card'],outcome=active['outcome'],current_bowler=current_bowler,
    opponent=active['opponent'],
    opponent_card=active['opponent_card']),games=[dict(stage=g['stage'],number=g['number'],
    opponent=g['opponent'],
    opponent_score=g['opponent_card']['total']
        if g['opponent_card']['complete'] else None,
    score=g['card']['total'] if g['card']['complete'] else None,outcome=g['outcome'],bonus=(t['win_bonus'] if g['outcome']=='win' else t['tie_bonus'] if g['outcome']=='tie' else 0) if g['stage']=='qualifying' and g['card']['complete'] and g['outcome'] else None) for g in games])


# B10-D: official advancement, independent of individual game outcomes.
import json
STAGES=('qualifying','quarterfinal','semifinal','stepladder','championship')

def round_totals(games):
    return {
        stage:dict(
            pins=sum(
                g['card']['total'] for g in games
                if g['stage']==stage and g['card']['complete']
            ),
            completed=sum(
                g['stage']==stage and g['card']['complete']
                for g in games
            ),
            opponent_pins=sum(
                g['opponent_card']['total'] for g in games
                if g['stage']==stage and g['opponent_card']['complete']
            ),
            opponent_completed=sum(
                g['stage']==stage and g['opponent_card']['complete']
                for g in games
            )
        )
        for stage in STAGES
    }


def legacy_round_totals(games):
    return {stage:dict(pins=sum(g['card']['total'] for g in games if g['stage']==stage and g['card']['complete']),completed=sum(g['stage']==stage and g['card']['complete'] for g in games)) for stage in STAGES}

class RoundDecision(BaseModel):
    expected_version:int=Field(ge=1)
    decision:Literal['advance','eliminated','champion']
    seed:int|None=Field(default=None,ge=1,le=3)

@router.post('/api/bowling/tournaments/{tid}/round')
async def decide_round(tid:uuid.UUID,data:RoundDecision,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request)
    t=await tournament_row(db,user,tid,True)
    if t['version']!=data.expected_version: raise HTTPException(409,'Refresh and retry')
    state=(await query(db,'SELECT * FROM bowling_tournament_state WHERE tournament_id=:id',id=tid)).mappings().one()
    if state['finished']: raise HTTPException(422,'Tournament already finished')
    games=[await game_data(db,g) for g in (await query(db,'SELECT * FROM bowling_tournament_games WHERE tournament_id=:id',id=tid)).mappings().all()]
    stage=max((g['stage'] for g in games),key=STAGES.index)
    current=[g for g in games if g['stage']==stage]
    if len(current)!=(t['qualifying_games'] if stage=='qualifying' else 2) or not all(g['card']['complete'] for g in current): raise HTTPException(422,'Complete all games in this round first')
    if stage=='qualifying' and any(g['outcome'] is None for g in current): raise HTTPException(422,'Record all qualifying outcomes first')
    if data.decision=='champion' and stage!='championship' or data.decision=='advance' and stage=='championship': raise HTTPException(422,'Invalid round decision')
    seed=state['seed']; next_stage=None
    if data.decision=='advance':
        if stage=='semifinal':
            if data.seed is None: raise HTTPException(422,'Official final seed required')
            seed=data.seed; next_stage='championship' if seed==1 else 'stepladder'
        else: next_stage=STAGES[STAGES.index(stage)+1]
    results=dict(state['round_results']); results[stage]=data.decision
    if next_stage:
        for n in (1,2):
            gid=uuid.uuid4()
            await query(db,'INSERT INTO bowling_tournament_games (id,tournament_id,stage,number) VALUES (:id,:tid,:stage,:n)',id=gid,tid=tid,stage=next_stage,n=n)
            if n==1: await query(db,'UPDATE bowling_tournament_state SET active_game=:gid WHERE tournament_id=:tid',gid=gid,tid=tid)
    await query(db,'UPDATE bowling_tournament_state SET round_results=CAST(:results AS jsonb),seed=:seed,finished=:finished WHERE tournament_id=:tid',results=json.dumps(results),seed=seed,finished=next_stage is None,tid=tid)
    await query(db,'UPDATE bowling_tournaments SET version=version+1 WHERE id=:id',id=tid)
    await db.commit()
    return {'ok':True}
