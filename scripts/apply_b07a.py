from pathlib import Path
import subprocess
assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='dev/bowling'
assert subprocess.check_output(['git','rev-parse','--short=7','HEAD'],text=True).strip()=='389da67'
p=Path('templates/sports/bowling_b02.html'); s=p.read_text()
assert 'bowling-mobile-b07a' not in s
s=s.replace('</head>','<link rel="stylesheet" href="/static/css/bowling-mobile-b07a.css?v=B07A"></head>')
s=s.replace('</body>','<script src="/static/js/sports/bowling-mobile-b07a.js?v=B07A" defer></script></body>')
p.write_text(s)
print('B07-A installed')
