from pathlib import Path
import subprocess

def git(*args): return subprocess.check_output(['git',*args],text=True).strip()
if git('branch','--show-current')!='dev/bowling' or git('rev-parse','--short=7','HEAD')!='f5ee999': raise SystemExit('Expected dev/bowling at f5ee999')
changes={}
def patch(file,old,new):
    p=Path(file); s=changes.get(p,p.read_text())
    if s.count(old)!=1: raise SystemExit(f'Anchor mismatch: {file}: {old[:80]}')
    changes[p]=s.replace(old,new,1)
p='app/web/bowling_b02.py'
patch(p,"game:Literal['baker1','baker2']","game:Literal['baker1','baker2','peterson1','peterson2']")
patch(p,"AND kind LIKE 'baker%'", "")
patch(p,"s=score(row.state['games'][data.game]['rolls']['home'][0]); frame=s['current_frame']\n    if frame is None: raise HTTPException(422,'Game complete')\n    if s['frames'][-1]['balls']: frame+=1", """baker=data.game.startswith('baker')
    cards=row.state['games'][data.game]['rolls']['home']
    s=score(cards[0 if baker else data.slot]); frame=s['current_frame']
    if frame is None: raise HTTPException(422,'Game complete')
    if baker:
        if s['frames'][-1]['balls']: frame+=1
    else:
        from app.services.bowling_peterson import assignment_frame
        try: frame=assignment_frame(s)
        except ValueError as exc: raise HTTPException(422,str(exc)) from exc""")
patch(p,"if any(a['slot']!=data.slot and a['player_id']==data.player_id for a in existing):", """if not baker:
        # Compare each other position at its own current frame, not this slot's frame.
        all_rows=(await query(db,'SELECT slot,effective_frame,player_id FROM bowling_assignments WHERE game_id=:id ORDER BY effective_frame DESC',id=gid)).mappings().all()
        existing=[]
        for slot,rolls in enumerate(cards):
            other=score(rolls)
            if other['complete']: continue
            a=next((a for a in all_rows if a['slot']==slot and a['effective_frame']<=other['current_frame']),None)
            if a: existing.append(a)
    if any(a['slot']!=data.slot and a['player_id']==data.player_id for a in existing):""")
p='app/api/bowling.py'
patch(p,"if baker or data.pins is None or not 0<=data.pins<=300:","if baker or (data.pins is not None and not 0<=data.pins<=300):")
patch(p,"rolls=game['rolls'][data.side][data.slot]", """rolls=game['rolls'][data.side][data.slot]
            if not baker and data.action in ('undo','correct'):
                # Reject edits that move already attributed rolls across a substitution boundary.
                before=score(rolls)
                from app.services.bowling_match_service import query
                boundaries=(await query(db,\"SELECT a.effective_frame FROM bowling_assignments a JOIN bowling_games g ON g.id=a.game_id WHERE g.match_id=:mid AND g.kind=:kind AND a.slot=:slot AND a.effective_frame>1\",mid=mid,kind=data.game,slot=data.slot)).scalars().all()""")
patch(p,"            score(rolls)\n", """            after=score(rolls)
            if not baker and data.action in ('undo','correct'):
                for boundary in boundaries:
                    def offset(card): return sum(len(f['balls']) for f in card['frames'] if f['frame']<boundary)
                    if offset(before)!=offset(after): raise ValueError('Correction crosses a substitution boundary')
""")
# featured selection independent of broadcast mode
p='app/web/bowling_b02.py'
patch(p,"return dict(view(row),broadcast=await broadcast(db,mid),", "featured=(await query(db,'SELECT featured_slot FROM bowling_match_state WHERE match_id=:id',id=mid)).scalar_one()\n    return dict(view(row),featured_slot=featured,broadcast=await broadcast(db,mid),")
patch(p,"# B02-HF2: Bowling team logo upload", """class Featured(BaseModel):
    expected_version:int=Field(ge=1)
    slot:int=Field(ge=0,le=4)

@router.patch('/api/bowling/setup/{mid}/featured')
async def featured(mid:uuid.UUID,data:Featured,request:Request,user=Depends(require_current_user),db=Depends(get_session)):
    require_same_origin_mutation(request)
    row=await load(db,user,mid,True)
    if row.version!=data.expected_version: raise HTTPException(409,'Refresh and retry')
    await query(db,'UPDATE bowling_match_state SET featured_slot=:slot WHERE match_id=:id',slot=data.slot,id=mid)
    await query(db,'UPDATE bowling_matches SET version=version+1 WHERE id=:id',id=mid)
    await db.commit()
    from app.services.bowling_broadcast import notify
    await notify(mid)
    return {'ok':True}

# B02-HF2: Bowling team logo upload""")
p='templates/sports/bowling_b02.html'
patch(p,'<option value="baker2">Baker 2</option></select>','<option value="baker2">Baker 2</option><option value="peterson1">Peterson 1</option><option value="peterson2">Peterson 2</option></select>')
patch(p,'bowling-b02.js?v=B03" defer></script>','bowling-b02.js?v=B04" defer></script><script src="/static/js/sports/bowling-peterson-b04.js?v=B04" defer></script>')
p='static/js/sports/bowling-b02.js'
patch(p,"$('game').onchange=()=>{if(state)render()}","$('game').onchange=()=>{if(state){render();renderBroadcast()}}")
patch(p,"function render(){const game=$('game').value;", "function render(){const game=$('game').value;if(game.startsWith('peterson'))return renderPeterson(game);")
patch(p,"const b=state.broadcast;", "const b=state.broadcast; $('broadcast-show').disabled=$('game').value.startsWith('peterson');")
patch(p,"active_game:$('game').value,broadcast_mode:mode", "active_game:mode==='hidden'?state.broadcast.active_game:$('game').value,broadcast_mode:mode")
for p,s in changes.items():
    if git('status','--porcelain','--',str(p)): raise SystemExit(f'Not clean: {p}')
    if p.suffix=='.py': compile(s,str(p),'exec')
for p,s in changes.items(): p.write_text(s)
print('B04 applied')
