from pathlib import Path
import subprocess
if subprocess.check_output(['git','branch','--show-current'],text=True).strip()!='dev/bowling': raise SystemExit('Wrong branch')
changes=[('app/main.py','from app.api.bowling import router as bowling_router','from app.web.bowling_b02 import router as bowling_b02_router'),('app/main.py','app.include_router(bowling_router)','app.include_router(bowling_b02_router)')]
# Use the actual B01 registration lines, with a fallback for alias spelling.
p=Path('app/main.py'); s=p.read_text(); import re
m=re.search(r'^from app\.api\.bowling import router as (\w+)$',s,re.M)
if not m: raise SystemExit('B01 import missing')
anchor='app.include_router('+m.group(1)+')'
if anchor not in s: raise SystemExit('B01 registration missing')
t=Path('templates/sports/select.html'); html=t.read_text(); marker='</div></main></body></html>'
if marker not in html: raise SystemExit('Sport selector anchor missing')
if 'bowling_b02_router' not in s: s=s.replace(m.group(0),m.group(0)+'\nfrom app.web.bowling_b02 import router as bowling_b02_router').replace(anchor,anchor+'\napp.include_router(bowling_b02_router)')
if '/bowling/games' not in html: html=html.replace(marker,'<section class="card"><h2>Bowling</h2><p>Teams, rosters and Baker scoring.</p><form action="/bowling/games" method="get"><button>Open Bowling</button></form></section>'+marker)
p.write_text(s);t.write_text(html)
print('B02 registered')
