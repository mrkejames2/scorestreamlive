# B01 R3 — local integration candidate
Extract from ~/projects/scorestreamlive on dev/bowling. Do not use R1/R2 or apply their incompatible migration. If either was already applied, stop and report current migration. No separate compose configuration.

    unzip -o ScoreStreamLive_B01_R3.zip
    python3 scripts/apply_b01.py
    bash scripts/validate_b01.sh
    sudo docker compose up -d --build
    sudo docker compose exec app alembic heads
    sudo docker compose exec app alembic current

Only upgrade if current is 20261016_0043 and sole head is 20261207_0044. Back up local database first.

    sudo docker compose exec app alembic upgrade head
    sudo docker compose exec app alembic current

Validate authenticated API via /docs: create match (home/away names), list, GET /api/bowling/matches/{mid}, PATCH with expected_version, game, slot (zero-based), side, action and pins/index/name as appropriate. Test both Baker sides, five home Peterson cards, opponent final scores, undo/correct, stale version 409, cross-club denial, refresh persistence. Run existing cumulative FAST/FULL validation before acceptance. No production deployment yet.

Seven normalized tables replace R2 JSONB. SQLAlchemy parameterized SQL service, not ORM models yet. Existing team/player/game integration, assigned operator access, substitutions, broadcast state API and committed Socket.IO notifications remain pending; no UI or match points in this candidate. Director/Manager only. No database integration test performed in packaging environment. Downgrade drops bowling data; do not run casually. Do not switch to a branch missing migration 0044 while shared DB is upgraded.
