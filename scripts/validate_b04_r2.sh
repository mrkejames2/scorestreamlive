#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
python3 -m compileall -q app/services/bowling_rotation.py app/api/bowling.py app/schemas/bowling.py app/services/bowling_match_service.py
PYTHONPATH=. python3 - <<'PY'
from app.services.bowling_rotation import replace_frame
from app.services.bowling_scoring_service import score
r=[7,3,8,1]+[0,0]*8
assert score(replace_frame(r,2,[10]))['total']==30
assert score(replace_frame([10]*12,1,[9,0]))['total']==279
assert score(replace_frame([0,0]*10,10,[10,10,10]))['total']==30
try: replace_frame(r,2,[8,3])
except ValueError: pass
else: raise AssertionError('Invalid frame accepted')
print('Frame replacement PASS')
PY
if command -v node >/dev/null; then node --check static/js/sports/bowling-peterson-b04.js; node --check static/js/sports/bowling-b02.js; fi
git diff --check
curl -fsS "${BASE_URL:-http://localhost:8000}/health/ready"
echo 'B04-R2 targeted checks PASS; database and browser acceptance pending'
