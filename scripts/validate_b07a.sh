#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --check
node --check static/js/sports/bowling-mobile-b07a.js
 grep -q 'bowling-mobile-b07a.js?v=B07A' templates/sports/bowling_b02.html
curl -fsS "${BASE_URL:-http://localhost:8000}/health/ready"
echo ' B07-A static checks PASS; mobile browser acceptance pending'
