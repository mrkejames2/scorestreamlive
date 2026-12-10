from pathlib import Path
import subprocess

def git(*args): return subprocess.check_output(['git',*args],text=True).strip()
assert git('branch','--show-current')=='dev/bowling','Wrong branch'
assert git('rev-parse','--short=7','HEAD')=='877b24a','Wrong checkpoint'
changes={}
def patch(path,old,new):
    p=Path(path); s=changes.get(p,p.read_text()); assert s.count(old)==1,(path,old); changes[p]=s.replace(old,new)
patch('app/main.py','app.include_router(bowling_b02_router)','from app.web.bowling_b03 import router as bowling_b03_router\napp.include_router(bowling_b02_router)\napp.include_router(bowling_b03_router)')
patch('app/api/bowling.py','    await db.commit(); return view(await load(db,user,mid))','    await db.commit()\n    from app.services.bowling_broadcast import notify\n    await notify(mid)\n    return view(await load(db,user,mid))')
patch('app/web/bowling_b02.py','    return dict(view(row),visitor_labels=labels,','    from app.web.bowling_b03 import broadcast\n    return dict(view(row),broadcast=await broadcast(db,mid),visitor_labels=labels,')
patch('app/sockets.py','    room = game_room(game_id, audience)  # type: ignore[arg-type]','    if session.get("bowling_room"):\n        await sio.leave_room(sid, session["bowling_room"])\n        session["bowling_room"] = None\n    room = game_room(game_id, audience)  # type: ignore[arg-type]')
patch('templates/sports/bowling_b02.html','<div id="lineup"></div>','<section><h3>Broadcast</h3><p id="broadcast-status"></p><button id="broadcast-show" type="button">Show selected Baker</button><button id="broadcast-hide" type="button">Hide overlay</button><a id="broadcast-link" target="_blank" rel="noopener">Open overlay</a> <button id="broadcast-copy" type="button">Copy browser source URL</button></section><div id="lineup"></div>')
patch('templates/sports/bowling_b02.html','bowling-b02.js?v=B02-HF2','bowling-b02.js?v=B03')
patch('static/js/sports/bowling-b02.js','$(\'control\').hidden=false;render()','$(\'control\').hidden=false;render();renderBroadcast()')
patch('static/js/sports/bowling-b02.js','run(dashboard);', '''function renderBroadcast(){
 const b=state.broadcast; $('broadcast-status').textContent=b.broadcast_mode==='baker_live'?'Visible: '+b.active_game:'Hidden';
 $('broadcast-link').href='/bowling/overlay/'+mid;
}
async function setBroadcast(mode){await api('broadcast/'+mid,'PATCH',{expected_version:state.version,active_game:$('game').value,broadcast_mode:mode});await load()}
$('broadcast-show').onclick=()=>run(()=>setBroadcast('baker_live'));
$('broadcast-hide').onclick=()=>run(()=>setBroadcast('hidden'));
$('broadcast-copy').onclick=()=>run(async()=>{const url=$('broadcast-link').href;if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(url);$('status').textContent='Browser source URL copied'}else{window.prompt('Copy browser source URL',url)}});
run(dashboard);''')
for p,s in changes.items():
    assert not git('status','--porcelain','--',str(p)),f'Modified tracked file: {p}'
    if p.suffix=='.py': compile(s,str(p),'exec')
for p,s in changes.items(): p.write_text(s)
print('B03 applied; no migration required')
