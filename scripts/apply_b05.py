from pathlib import Path
import subprocess

def git(*args): return subprocess.check_output(['git',*args],text=True).strip()
assert git('branch','--show-current')=='dev/bowling' and git('rev-parse','--short=7','HEAD')=='f854403', 'Wrong baseline'
assert not git('status','--porcelain','--untracked-files=no'), 'Tracked changes present'
changes={}
def patch(path,pairs):
    s=Path(path).read_text()
    for a,b in pairs:
        assert s.count(a)==1,(path,a)
        s=s.replace(a,b)
    if path.endswith('.py'): compile(s,path,'exec')
    changes[path]=s
patch('app/web/bowling_b03.py',[
('SELECT active_game,broadcast_mode FROM','SELECT active_game,broadcast_mode,featured_auto,featured_slot FROM'),
("active_game:Literal['baker1','baker2']","active_game:Literal['baker1','baker2','peterson1','peterson2']"),
("broadcast_mode:Literal['hidden','baker_live']","broadcast_mode:Literal['hidden','baker_live','peterson_live']"),
('    await query(db,\'UPDATE bowling_match_state SET active_game',"    if data.broadcast_mode!='hidden' and not data.active_game.startswith(data.broadcast_mode.split('_')[0]): raise HTTPException(422,'Scene and game mismatch')\n    await query(db,'UPDATE bowling_match_state SET active_game"),
("SELECT id,home,away,version FROM bowling_matches","SELECT id,home,away,version,club_id FROM bowling_matches"),
("if b['broadcast_mode']!='baker_live' or b['active_game'] not in ('baker1','baker2'): return result","if b['broadcast_mode']=='hidden' or not b['active_game'].startswith(b['broadcast_mode'].split('_')[0]): return result"),
('    return dict(result,home=r.home', '''    if b['broadcast_mode']=='peterson_live':
        from app.services.bowling_presentation import featured_slot, display_total
        game=row.state['games'][b['active_game']]
        cards={side:[score(rolls) for rolls in game['rolls'][side]] for side in ('home','away')}
        assignments=(await query(db,"SELECT a.slot,a.effective_frame,p.name FROM bowling_assignments a JOIN bowling_games g ON g.id=a.game_id JOIN bowling_match_players p ON p.id=a.player_id AND p.match_id=g.match_id WHERE g.match_id=:id AND g.kind=:kind ORDER BY a.effective_frame DESC",id=mid,kind=b['active_game'])).mappings().all()
        def label(slot,frame):
            return next((a['name'] for a in assignments if a['slot']==slot and a['effective_frame']<=frame),'Unassigned')
        labels=(await query(db,'SELECT visitor_labels FROM bowling_matches WHERE id=:id',id=mid)).scalar_one()
        slot=featured_slot(cards['home'],None if b['featured_auto'] else b['featured_slot'])
        sponsors=(await query(db,"SELECT name,artwork_url FROM sponsors WHERE club_id=:cid AND is_active AND artwork_url LIKE '/api/sponsor-assets/%' AND (starts_at IS NULL OR starts_at<=now()) AND (ends_at IS NULL OR ends_at>=now()) ORDER BY display_order,name,id",cid=r.club_id)).mappings().all()
        return dict(result,home=r.home,away=r.away,branding=dict(t) if t else {},cards=cards,featured=slot,home_names=[label(i,c['current_frame'] or 10) for i,c in enumerate(cards['home'])],frame_names=[label(slot,f) for f in range(1,11)],away_names=list('ABCDE' if labels=='alpha' else '12345'),overrides=game['opponent'],totals={'home':sum(c['total'] for c in cards['home']),'away':display_total(cards['away'],game['opponent'])},sponsors=[dict(s) for s in sponsors])
    return dict(result,home=r.home''')])
patch('app/web/bowling_b02.py',[
('    slot:int=Field(ge=0,le=4)\n\n@router.patch','    slot:int|None=Field(default=None,ge=0,le=4)\n\n@router.patch'),
("SET featured_slot=:slot WHERE match_id=:id',slot=data.slot,id=mid","SET featured_slot=COALESCE(:slot,featured_slot),featured_auto=:auto WHERE match_id=:id',slot=data.slot,auto=data.slot is None,id=mid"),
("await db.commit(); return {'ok':True}\n\n\nclass Featured", "await db.commit()\n    from app.services.bowling_broadcast import notify\n    await notify(mid)\n    return {'ok':True}\n\n\nclass Featured")])
patch('static/js/sports/bowling-b02.js',[
("$('broadcast-show').disabled=$('game').value.startsWith('peterson'); $('broadcast-status').textContent=b.broadcast_mode==='baker_live'?'Visible: '+b.active_game:'Hidden';","$('broadcast-show').disabled=false; $('broadcast-status').textContent=b.broadcast_mode!=='hidden'?'Visible: '+b.active_game:'Hidden'; $('featured-mode').value=b.featured_auto?'auto':String(b.featured_slot);"),
("setBroadcast('baker_live')","setBroadcast($('game').value.startsWith('peterson')?'peterson_live':'baker_live')"),
('run(dashboard);',"$('featured-mode').onchange=()=>run(async()=>{const v=$('featured-mode').value;await api('setup/'+mid+'/featured','PATCH',{expected_version:state.version,slot:v==='auto'?null:Number(v)});await load()});\nrun(dashboard);")])
patch('templates/sports/bowling_b02.html', [('Show selected Baker','Show selected game'),('<p id="broadcast-status"></p>','<p id="broadcast-status"></p><label>Featured home bowler <select id="featured-mode"><option value="auto">Auto</option>'+''.join(f'<option value="{i}">Bowler {i+1}</option>' for i in range(5))+'</select></label>'),('bowling-b02.js?v=B04-R2','bowling-b02.js?v=B05')])
patch('templates/sports/bowling_overlay_b03.html',[('</head>','<link rel="stylesheet" href="/static/css/bowling-peterson-b05.css?v=B05"></head>'),('<main id="board"','<aside id="peterson-team" hidden></aside><aside id="peterson-sponsor" hidden></aside><main id="board"'),('<script src="/static/js/sports/bowling-overlay-b03.js?v=B03">','<script src="/static/js/sports/bowling-peterson-overlay-b05.js?v=B05"></script><script src="/static/js/sports/bowling-overlay-b03.js?v=B05">')])
patch('static/js/sports/bowling-overlay-b03.js', [('function render(s){','function render(s){hidePeterson();if(s.broadcast_mode===\'peterson_live\'&&s.cards){renderPetersonOverlay(s);return;}board.classList.remove(\'peterson\');'),('catch(e){board.hidden=true}','catch(e){board.hidden=true;hidePeterson()}')])
for path,s in changes.items(): Path(path).write_text(s)
print('B05 applied')
