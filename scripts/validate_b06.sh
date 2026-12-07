#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose exec -T app python - <<'PY'
from app.services.bowling_points import match_points,effective
from app.services.bowling_scoring_service import score
kinds=['baker1','baker2','peterson1','peterson2']
def games(h,a):
 return {k:{'rolls':{'home':[h[:] for _ in range(1 if k.startswith('baker') else 5)],'away':[a[:] for _ in range(1 if k.startswith('baker') else 5)]},'opponent':[None]*5} for k in kinds}
assert match_points(games([],[]))['decided']==0
assert match_points(games([10]*12,[0]*20))['points']==[30,0]
assert match_points(games([0]*20,[0]*20))['points']==[15,15]
assert match_points(games([0]*20,[10]*12))['points']==[0,30]
assert effective(score([7,2]),0)==(9,False)
assert effective(score([]),0)==(0,True)
g=games([0]*20,[]);g['peterson1']['opponent'][0]=0
assert match_points(g)['decided']==1
print('Match points PASS')
PY
if command -v node >/dev/null; then node --check static/js/sports/bowling-summary-b06.js; node --check static/js/sports/bowling-peterson-b04.js; node --check static/js/sports/bowling-overlay-b03.js; fi
git diff --check
curl -fsS "${BASE_URL:-http://localhost:8000}/health/ready"
echo ' B06 targeted PASS; browser and integration acceptance pending'
