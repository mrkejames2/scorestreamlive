#!/usr/bin/env bash
set -euo pipefail
python3 -m compileall -q app/web/bowling_b03.py app/web/bowling_b02.py app/services/bowling_presentation.py
python3 - <<'PY'
from app.services.bowling_presentation import featured_slot,display_total
cards=[{'current_frame':2,'total':20}]+[{'current_frame':1,'total':0} for _ in range(4)]
assert featured_slot(cards,None)==1
assert featured_slot(cards,4)==4
assert display_total(cards,[None,100,None,None,None])==120
print('Presentation helpers PASS')
PY
if command -v node >/dev/null; then for f in static/js/sports/bowling-{b02,overlay-b03,peterson-overlay-b05}.js; do node --check "$f"; done; fi
git diff --check
curl -fsS "${BASE_URL:-http://localhost:8000}/health/ready"
echo 'B05 targeted PASS; authenticated integration and browser acceptance pending'
