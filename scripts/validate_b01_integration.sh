#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/validate_b01.sh
bash scripts/regression/bowling_api.sh
