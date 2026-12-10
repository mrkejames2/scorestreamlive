"""Register B01 router without replacing unrelated application code."""
from pathlib import Path
import subprocess

if subprocess.check_output(['git','branch','--show-current'], text=True).strip() != 'dev/bowling':
    raise SystemExit('Expected dev/bowling branch')
main = Path('app/main.py')
s = main.read_text()
a = 'from app.api.futsal_clock import router as futsal_clock_router'
b = 'app.include_router(futsal_clock_router)'
x = 'from app.api.bowling import router as bowling_router'
y = 'app.include_router(bowling_router)'
if not Path('alembic/versions/20261016_0043_m21f_my_team.py').is_file():
    raise SystemExit('Expected migration 0043 missing')
if x in s and y in s:
    print('Bowling router already registered')
elif s.count(a) == 1 and s.count(b) == 1 and 'bowling_router' not in s:
    main.write_text(s.replace(a, a+'\n'+x).replace(b,b+'\n'+y))
    print('Bowling router registered')
else:
    raise SystemExit('Unexpected app/main.py; no changes made')
