#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH=. python3 -m unittest discover -s scripts/regression -p test_bowling_b01.py
python3 -m compileall -q app/api/bowling.py app/services/bowling* app/schemas/bowling.py alembic/versions/20261207_0044_bowling.py
 git diff --check
 echo 'B01 targeted scoring and syntax PASS; integration pending'
