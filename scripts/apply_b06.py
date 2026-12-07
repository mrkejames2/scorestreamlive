from pathlib import Path
import subprocess
assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='dev/bowling'
assert subprocess.check_output(['git','rev-parse','--short=7','HEAD'],text=True).strip()=='865d6d9'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],text=True).strip(), 'Tracked files must be clean'
changes={}
def patch(path,old,new):
    p=Path(path); s=changes.get(p,p.read_text()); assert s.count(old)==1,(path,old); changes[p]=s.replace(old,new)
p='app/api/bowling.py'
patch(p,'    state=row.state\n    return dict(', '    state=row.state\n    from app.services.bowling_points import match_points\n    return dict(match_points=match_points(state[\'games\']),')
p='app/web/bowling_b03.py'
patch(p,"Literal['hidden','baker_live','peterson_live']","Literal['hidden','baker_live','peterson_live','baker_summary','peterson_summary','match_summary']")
patch(p,"data.broadcast_mode!='hidden' and not", "data.broadcast_mode not in ('hidden','match_summary') and not")
patch(p,"b['broadcast_mode']=='hidden' or not b['active_game'].startswith(b['broadcast_mode'].split('_')[0])", "b['broadcast_mode']=='hidden'")
patch(p,"    if b['broadcast_mode']=='peterson_live':",'''    from app.services.bowling_points import match_points
    result['match_points']=match_points(row.state['games'])
    if b['broadcast_mode'].endswith('_summary'):
        labels=(await query(db,'SELECT visitor_labels FROM bowling_matches WHERE id=:id',id=mid)).scalar_one()
        names=(await query(db,"SELECT g.kind,a.slot,p.name FROM bowling_assignments a JOIN bowling_games g ON g.id=a.game_id JOIN bowling_match_players p ON p.id=a.player_id AND p.match_id=g.match_id WHERE g.match_id=:id ORDER BY a.effective_frame",id=mid)).mappings().all()
        sponsors=(await query(db,"SELECT name,artwork_url FROM sponsors WHERE club_id=:cid AND is_active AND artwork_url LIKE '/api/sponsor-assets/%' AND (starts_at IS NULL OR starts_at<=now()) AND (ends_at IS NULL OR ends_at>=now()) ORDER BY display_order,name,id",cid=r.club_id)).mappings().all()
        return dict(result,home=r.home,away=r.away,branding=dict(t) if t else {},summary_names={k:[' / '.join(dict.fromkeys(n['name'] for n in names if n['kind']==k and n['slot']==i)) or 'Bowler '+str(i+1) for i in range(5)] for k in ('peterson1','peterson2')},away_names=list('ABCDE' if labels=='alpha' else '12345'),sponsors=[dict(s) for s in sponsors])
    if b['broadcast_mode']=='peterson_live':''')
patch(p,"overrides=game['opponent'],totals=", "overrides=[o if not game['rolls']['away'][i] else None for i,o in enumerate(game['opponent'])],totals=")
p='app/services/bowling_presentation.py'
patch(p,"return sum(c['total'] if o is None else o for c,o in zip(cards,overrides))","from app.services.bowling_points import effective\n    return sum(effective(c,o)[0] for c,o in zip(cards,overrides))")
p='static/js/sports/bowling-peterson-b04.js'
patch(p,"const opponent=state.games[game].opponent;","const saved=state.games[game].opponent, opponent=saved.map((o,i)=>state.games[game].rolls.away[i].length?null:o);")
patch(p,"${c.total} · ${c.complete?'FINAL':'F'+c.current_frame}","${side==='away'&&opponent[i]!==null?opponent[i]:c.total} · ${side==='away'&&opponent[i]!==null?'MANUAL FINAL':c.complete?'FINAL':'F'+c.current_frame}")
patch(p,"input.placeholder='Final override';input.value=opponent[i]??'';","input.placeholder='Manual final (unplayed only)';input.value=saved[i]??'';input.disabled=!!state.games[game].rolls.away[i].length;if(input.disabled&&saved[i]!==null)el('small','Saved manual score ignored: live scoring active',row);")
patch(p,"button(row,'Save override'","button(row,'Save manual final'")
patch(p,"pins:input.value===''?null:Number(input.value)})});","pins:input.value===''?null:Number(input.value)})},input.disabled);if(saved[i]!==null)button(row,'Clear manual final',()=>pChange(game,side,i,'opponent',{pins:null}));")
p='static/js/sports/bowling-b02.js'
patch(p,"const b=state.broadcast;", "const b=state.broadcast; $('match-points').textContent=state.match_points.points.join(' – ')+' match points • '+state.match_points.decided+'/30 decided';")
patch(p,"?'Visible: '+b.active_game:","?'Visible: '+b.broadcast_mode+' / '+b.active_game:")
patch(p,"$('broadcast-hide').onclick", "$('broadcast-summary').onclick=()=>run(()=>setBroadcast($('game').value.startsWith('peterson')?'peterson_summary':'baker_summary'));\n$('broadcast-final').onclick=()=>run(()=>setBroadcast('match_summary'));\n$('broadcast-hide').onclick")
p='templates/sports/bowling_b02.html'
patch(p,'<p id="broadcast-status"></p>','<p id="broadcast-status"></p><p id="match-points"></p><button type="button" id="broadcast-summary">Show selected game summary</button><button type="button" id="broadcast-final">Show match summary</button>')
patch(p,'bowling-b02.js?v=B05','bowling-b02.js?v=B06');patch(p,'bowling-peterson-b04.js?v=B04-R2','bowling-peterson-b04.js?v=B06')
p='static/js/sports/bowling-overlay-b03.js'
patch(p,'function render(s){hidePeterson();','function render(s){hidePeterson();hideSummary();if(s.broadcast_mode.endsWith("_summary")&&s.match_points){board.hidden=true;renderSummary(s);return;}')
patch(p,'renderPetersonOverlay(s);return;','renderPetersonOverlay(s);appendMatchPoints(s);return;')
patch(p,'board.hidden=false;}','appendMatchPoints(s);board.hidden=false;}')
patch(p,'board.hidden=true;hidePeterson()}','board.hidden=true;hidePeterson();hideSummary()}')
p='templates/sports/bowling_overlay_b03.html'
patch(p,'</head>','<link rel="stylesheet" href="/static/css/bowling-summary-b06.css?v=B06"></head>')
patch(p,'<main id="board"','<section id="bowling-summary" hidden></section><main id="board"')
patch(p,'<script src="/static/js/sports/bowling-overlay-b03.js?v=B05">','<script src="/static/js/sports/bowling-summary-b06.js?v=B06"></script><script src="/static/js/sports/bowling-overlay-b03.js?v=B06">')
for p,s in changes.items():
    if p.suffix=='.py': compile(s,str(p),'exec')
for p,s in changes.items(): p.write_text(s)
print('B06 applied')
