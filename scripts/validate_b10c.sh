#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile app/web/bowling_tournaments.py
if command -v node >/dev/null; then node --check static/js/sports/bowling-tournament-overlay-b10c.js; node --check static/js/sports/bowling-tournament-b10b.js; fi
git diff --check
sudo docker compose exec -T app python -c 'from app.main import app; paths={r.path for r in app.routes}; assert "/api/bowling/tournaments/public/{tid}" in paths; assert "/bowling/tournaments/overlay/{tid}" in paths; print("B10-C routes PASS")'
curl -fsS http://localhost:8000/health/ready
printf '\nB10-C targeted checks PASS\n'
