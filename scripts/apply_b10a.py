"""Run from repository root after extracting B10-A files."""
from pathlib import Path
import subprocess
root=Path.cwd()
assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='dev/bowling'
assert subprocess.check_output(['git','rev-parse','--short=7','HEAD'],text=True).strip()=='ec8eee1'
changes={
'app/main.py':('app.include_router(bowling_b03_router)','app.include_router(bowling_b03_router)\nfrom app.web.bowling_tournaments import router as bowling_tournaments_router\napp.include_router(bowling_tournaments_router)'),
 'templates/sports/bowling_b02.html':('<h1>ScoreStreamLive Bowling</h1>','<h1>ScoreStreamLive Bowling</h1><p><a href="/bowling/tournaments">Bowling Tournaments</a> — additional Baker tournament formats</p>')}
prepared={}
for name,(old,new) in changes.items():
 p=root/name;s=p.read_text();assert s.count(old)==1 and new not in s,name;prepared[p]=s.replace(old,new,1)
for p,s in prepared.items():p.write_text(s)
print('B10-A registration and navigation installed')
