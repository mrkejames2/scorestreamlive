# B01 R4 supplemental validation
Extract in repository root on dev/bowling. No application or migration changes.
Run `sudo env VALIDATION_MODE=local BASE_URL=http://localhost:8000 bash scripts/validate_b01_integration.sh`.
Uses existing M15E disposable fixture setup/cleanup; do not run concurrently with other fixture validators. Local database only. Deletes test matches by returned UUID before fixture cleanup. If interrupted or a create response is lost, inspect disposable fixture records before retrying. No production use. Fresh GET checks committed state, not restart durability. Operator access is intentionally denied in B01; assignment support is deferred.

Baseline FAST: 30/35 passed. Account UX and Tenant Isolation manager expectations conflict with M19 AUTH-HF1 (c2e683a); Match-Day Workflow expects intentionally removed readiness UI (84bc931). Game Retrieval and Cohesive Product Theme suspected obsolete expectations, not confirmed. Full pre-B01 baseline not reproduced. Do not mark FAST passing or weaken security tests. Separate validation maintenance proposed. Human validation reported passed. HTTP integration pending VM execution.
