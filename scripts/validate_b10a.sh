#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile app/web/bowling_tournaments.py alembic/versions/20261212_0050_bowling_tournaments.py app/main.py
 git diff --check
sudo docker compose exec -T app python -c 'from app.main import app; paths={r.path for r in app.routes}; assert {"/bowling/tournaments","/bowling/tournaments/{tid}","/api/bowling/tournaments","/api/bowling/tournaments/{tid}"} <= paths; print("B10-A route imports PASS")'
sudo docker compose exec -T app alembic current
curl -fsS http://localhost:8000/health/ready
printf '\nB10-A syntax and route checks PASS; verify migration head and authenticated workflow separately.\n'
