#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile app/web/bowling_tournaments.py app/services/bowling_tournament_scoring.py
 git diff --check
sudo docker compose exec -T app python -c 'from app.main import app; assert any(r.path=="/api/bowling/tournaments/{tid}" and "PATCH" in r.methods for r in app.routes); print("B10-B route PASS")'
PYTHONPATH=. python3 scripts/regression/test_bowling_b10b.py
curl -fsS http://localhost:8000/health/ready
printf '\nB10-B targeted checks PASS\n'
