from pathlib import Path
import subprocess
if subprocess.check_output(['git','branch','--show-current'],text=True).strip()!='dev/bowling': raise SystemExit('Wrong branch')
api=Path('app/web/bowling_tournaments.py'); js=Path('static/js/sports/bowling-tournament-b10b.js'); overlay=Path('static/js/sports/bowling-tournament-overlay-b10c.js'); html=Path('templates/sports/bowling_tournaments.html'); oh=Path('templates/sports/bowling_tournament_overlay.html')
f={p:p.read_text() for p in (api,js,overlay,html,oh)}
def rep(p,a,b):
 if f[p].count(a)!=1: raise SystemExit(f'Anchor mismatch: {p}: {a[:80]}')
 f[p]=f[p].replace(a,b,1)
if 'current_bowler=current_bowler' not in f[api] or 'hf2-bowler-header' not in f[overlay]: raise SystemExit('HF1/HF2 required')
rep(api,"ORDER BY stage,number", "ORDER BY CASE stage WHEN 'qualifying' THEN 0 WHEN 'quarterfinal' THEN 1 WHEN 'semifinal' THEN 2 WHEN 'stepladder' THEN 3 ELSE 4 END,number".replace("'", "\\'"))
rep(api,"ORDER BY number',id=tid", "ORDER BY CASE stage WHEN \\'qualifying\\' THEN 0 WHEN \\'quarterfinal\\' THEN 1 WHEN \\'semifinal\\' THEN 2 WHEN \\'stepladder\\' THEN 3 ELSE 4 END,number',id=tid")
rep(api,"    row['totals']=totals", "    row['rounds']=round_totals(row['games'])\n    row['totals']=totals")
rep(api,"    allowed=set(","    state=(await query(db,'SELECT * FROM bowling_tournament_state WHERE tournament_id=:id',id=tid)).mappings().one()\n    if action in ('lineup','substitute','roll','undo','frame','final','outcome') and (state['finished'] or g['stage'] in state['round_results']): raise HTTPException(422,'Official round closed; scoring locked')\n    allowed=set(")
rep(api,"standing=state['standing'],totals=", "standing=state['standing'],rounds=round_totals(games),round_results=state['round_results'],seed=state['seed'],finished=state['finished'],totals=")
f[api]+='''

# B10-D: official advancement, independent of individual game outcomes.
import json
STAGES=('qualifying','quarterfinal','semifinal','stepladder','championship')

def round_totals(games):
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
'''
rep(js,"async function change(action,extra={})", "async function decide(decision,seed=null){if(busy||!confirm('Confirm official round result? This locks completed round scores.'))return;busy=true;root.inert=true;try{const r=await fetch(url+'/round',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({expected_version:t.version,decision,seed})});if(!r.ok){const d=await r.json();throw Error(d.detail||'Round update failed');}await load();$('status').textContent='Round saved';}catch(e){$('status').textContent=e.message;}finally{busy=false;root.inert=false;}}\nasync function change(action,extra={})")
rep(js," if(tab==='setup'){", " if(t.state.finished||t.state.round_results[g.stage]){el('p','Official round closed — scores locked',root);return;}\n if(tab==='setup'){")
rep(js,"const rank=el('input','',root);", "for(const [stage,r] of Object.entries(t.rounds))if(stage!=='qualifying'&&t.games.some(g=>g.stage===stage))el('p',`${stage}: ${r.pins} pins · ${r.completed}/2 · ${t.state.round_results[stage]||'Pending'}`,root);\n  const stage=t.games.at(-1).stage;const round=t.games.filter(g=>g.stage===stage);\n  if(t.state.finished)el('h3',t.state.round_results[stage]==='champion'?'CHAMPION':'Tournament complete',root);\n  else if(round.every(g=>g.card.complete&&(stage!=='qualifying'||g.outcome))){const seed=stage==='semifinal'?select(root,[['1','Seed 1'],['2','Seed 2'],['3','Seed 3']],'2'):null;button(root,stage==='championship'?'Confirm champion':'Advance (official result)',()=>decide(stage==='championship'?'champion':'advance',seed?Number(seed.value):null));button(root,'Confirm eliminated',()=>decide('eliminated'));}\n  const rank=el('input','',root);")
rep(js,"for(const [v,l] of [['win','WIN +'+t.win_bonus],['tie','TIE +'+t.tie_bonus],['loss','LOSS +0']])", "for(const [v,l] of (g.stage==='qualifying'?[['win','WIN +'+t.win_bonus],['tie','TIE +'+t.tie_bonus],['loss','LOSS +0']]:[]))")
rep(js,"!g.outcome);}","g.stage==='qualifying'&&!g.outcome);if(!next)button(root,'Round results',()=>{tab='summary';render();});}")
rep(overlay,"const m=el('div','',scene,'metrics');", "const m=el('div','',scene,'metrics');if(a.stage!=='qualifying'){metric(m,a.stage.toUpperCase()+' PINS',s.rounds[a.stage].pins);metric(m,'ROUND GAMES',s.rounds[a.stage].completed+'/2');}if(s.finished)metric(m,'RESULT',Object.values(s.round_results).includes('champion')?'CHAMPION':'COMPLETE');")
rep(html,'bowling-tournament-b10b.js?v=B10C','bowling-tournament-b10b.js?v=B10D')
rep(oh,'bowling-tournament-overlay-b10c.js?v=B10C-HF2','bowling-tournament-overlay-b10c.js?v=B10D')
for p,v in f.items():
 if p.suffix=='.py': compile(v,str(p),'exec')
for p,v in f.items(): p.write_text(v)
print('B10-D anchors matched; installed')
