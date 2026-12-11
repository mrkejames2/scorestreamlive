# B08-A Independent game lineups

- New matches retain roster snapshots but start unassigned.
- Each game has an independent five-position lineup.
- Selecting an already assigned bowler swaps positions.
- Copy, clear and reset operate on a draft.
- Save commits the entire lineup atomically.
- Match version and tenant authorization are enforced.
- Recorded scores and substitution history lock the editor.
- Existing substitution controls remain available.
- No database migration.
- No scoring engine changes.
- Existing matches are not migrated or reset.
- Browser and authenticated integration acceptance required.
