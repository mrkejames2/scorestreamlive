#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/validate_b01.sh
python3 -m compileall -q app/web/bowling_b02.py alembic/versions/20261208_0045_bowling_roster.py scripts/apply_b02.py
if command -v node >/dev/null; then node --check static/js/sports/bowling-b02.js; fi
git diff --check
curl -fsS "${BASE_URL:-http://localhost:8000}/health/ready"
curl -fsS "${BASE_URL:-http://localhost:8000}/openapi.json" | python3 -c 'import json,sys; p=json.load(sys.stdin)["paths"]; assert "/api/bowling/teams" in p and "/api/bowling/setup/{mid}/assignment" in p'
echo 'B02 structural checks PASS; authenticated browser acceptance required'
