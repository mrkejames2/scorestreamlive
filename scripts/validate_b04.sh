#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m compileall -q app/api/bowling.py app/web/bowling_b02.py app/services/bowling_peterson.py
if command -v node >/dev/null; then node --check static/js/sports/bowling-b02.js; node --check static/js/sports/bowling-peterson-b04.js; fi
PYTHONPATH=. python3 - <<'PY'
from app.services.bowling_scoring_service import score
from app.services.bowling_peterson import assignment_frame
assert assignment_frame(score([]))==1
assert assignment_frame(score([10]))==2
for rolls in ([5],[10]*12):
    try: assignment_frame(score(rolls))
    except ValueError: pass
    else: raise AssertionError('Invalid substitution accepted')
assert score([10]*12)['total']==300
print('B04 scoring boundary checks PASS')
PY
curl -fsS "${BASE_URL:-http://localhost:8000}/openapi.json" | python3 -c 'import json,sys; p=json.load(sys.stdin)["paths"]; assert "patch" in p["/api/bowling/setup/{mid}/featured"]; print("B04 route checks PASS")'
git diff --check
echo 'B04 structural checks PASS; authenticated integration and browser acceptance pending'
