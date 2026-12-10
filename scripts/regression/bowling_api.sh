#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ "${VALIDATION_MODE:-}" == local && "${BASE_URL:-}" == http://localhost:8000 ]] || { echo 'Local localhost validation only'; exit 1; }
[[ $(git branch --show-current) == dev/bowling ]] || { echo 'Expected dev/bowling'; exit 1; }
docker compose exec -T app python -c 'from app.config import settings; assert settings.APP_ENV != "production"'
python3 scripts/regression/bowling_api.py
