#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m compileall -q app/web/bowling_b03.py app/services/bowling_broadcast.py app/api/bowling.py app/sockets.py
if command -v node >/dev/null; then node --check static/js/sports/bowling-overlay-b03.js; node --check static/js/sports/bowling-b02.js; fi
git diff --check
curl -fsS "${BASE_URL:-http://localhost:8000}/openapi.json" | python3 -c 'import json,sys; p=json.load(sys.stdin)["paths"]; assert "patch" in p["/api/bowling/broadcast/{mid}"]; assert "get" in p["/api/bowling/public/{mid}"]; print("B03 route checks PASS")'
code=$(curl -sS -o /dev/null -w '%{http_code}' "${BASE_URL:-http://localhost:8000}/api/bowling/public/00000000-0000-0000-0000-000000000000")
test "$code" = 404
printf 'B03 structural and missing-match checks PASS; authenticated and socket acceptance pending\n'
