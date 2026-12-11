# B08-B Peterson head-to-head overlay

Requirements: B08-02 and B08-02a.

- Display featured home bowler and matching visitor.
- Both rows share frame headings.
- Each row retains independent scoring progress.
- Existing featured-home rotation drives both rows.
- Manual finals display without fabricated frames.
- Numeric and alphabetical visitor labels supported.
- Compact styling scoped to Peterson lower-third.
- Existing upper scoreboard and sponsor unchanged.
- Existing match points and team ticker retained.
- Baker and summary scenes unchanged.
- No database migration or backend changes.
- Visual acceptance and browser validation required.


## Home-driven featured rotation

- Five-second broadcast-only completion hold.
- Home and visitor lower-third positions advance together.
- Visitor scoring does not control rotation.
- Score updates continue during the hold.
- Additional updates do not restart the timer.
- Manual featured selection bypasses the hold.
- Game and scene changes cancel pending timers.
- Fetch errors cancel pending timers.
- Final home matchup remains displayed at game completion.
- Rapid updates use the latest authoritative featured slot.
- No scoring API or database changes.
- Timing state is local to each overlay browser.
