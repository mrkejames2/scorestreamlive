# B07-A-HF5

Home Peterson manual final scores.

## Features

- Manual final scores for each home Peterson scorecard.
- Existing visitor final entry retained.
- Mixed manual and frame-by-frame scoring.
- Automatic team totals and match points.
- Manual finals excluded from automatic scoring rotation.
- Existing Clear Bowler action clears home manual finals.
- Broadcast totals and featured bowler presentation updated.

## Persistence

Migration 20261209_0049 adds nullable manual_final
to bowling_scorecards.

Home Peterson manual scores use this column.
Existing visitor and Baker storage is unchanged.

## Safety

Manual finals cannot replace recorded rolls.
Clear the bowler before changing scoring methods.

## Validation

Run targeted container scoring validation,
authenticated API testing, browser acceptance,
and cumulative bowling regression.

No Node.js required.
