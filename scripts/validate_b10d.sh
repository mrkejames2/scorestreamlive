#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile app/web/bowling_tournaments.py alembic/versions/20261212_0051_bowling_rounds.py
if command -v node >/dev/null; then node --check static/js/sports/bowling-tournament-b10b.js; node --check static/js/sports/bowling-tournament-overlay-b10c.js; fi
git diff --check
sudo docker compose exec -T app python -c 'from app.main import app; assert "/api/bowling/tournaments/{tid}/round" in {r.path for r in app.routes}; print("B10-D route PASS")'
curl -fsS http://localhost:8000/health/ready
