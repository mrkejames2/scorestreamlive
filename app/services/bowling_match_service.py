"""Normalized persistence; callers own the transaction and authorization."""
import uuid
from sqlalchemy import text
from types import SimpleNamespace
KINDS=('baker1','baker2','peterson1','peterson2')
async def query(db,sql,**params):
    return await db.execute(text(sql),params)
async def create_match(db,mid,cid,home,away):
    await query(db,'INSERT INTO bowling_matches (id,club_id,home,away,version) VALUES (:id,:cid,:home,:away,1)',id=mid,cid=cid,home=home,away=away)
    await query(db,'INSERT INTO bowling_match_state (match_id) VALUES (:id)',id=mid)
    for kind in KINDS:
        gid=uuid.uuid4(); baker=kind.startswith('baker')
        await query(db,'INSERT INTO bowling_games (id,match_id,kind) VALUES (:id,:mid,:kind)',id=gid,mid=mid,kind=kind)
        for side,count in [('home',1 if baker else 5),('away',1 if baker else 5)]:
            for slot in range(count):
                await query(db,'INSERT INTO bowling_scorecards (id,game_id,side,slot) VALUES (:id,:gid,:side,:slot)',id=uuid.uuid4(),gid=gid,side=side,slot=slot)
async def hydrate(db,row):
    state=dict(home=row.home,away=row.away,games={})
    for g in (await query(db,'SELECT id,kind FROM bowling_games WHERE match_id=:id',id=row.id)).all():
        baker=g.kind.startswith('baker'); game=dict(rolls={'home':[[] for _ in range(1 if baker else 5)],'away':[[] for _ in range(1 if baker else 5)]},lineup=[None]*5,opponent=[None]*5,home_finals=[None]*5)
        for r in (await query(db,'SELECT c.side,c.slot,r.pins FROM bowling_scorecards c JOIN bowling_rolls r ON r.scorecard_id=c.id WHERE c.game_id=:id ORDER BY r.position',id=g.id)).all(): game['rolls'][r.side][r.slot].append(r.pins)
        for r in (await query(db,'SELECT slot,name FROM bowling_lineups WHERE game_id=:id',id=g.id)).all(): game['lineup'][r.slot]=r.name
        for r in (await query(db,'SELECT slot,pins FROM bowling_opponent_scores WHERE game_id=:id',id=g.id)).all(): game['opponent'][r.slot]=r.pins
        if not baker:
            finals = await query(
                db,
                "SELECT slot,manual_final "
                "FROM bowling_scorecards "
                "WHERE game_id=:id AND side='home'",
                id=g.id
            )

            for final in finals.all():
                game['home_finals'][final.slot] = final.manual_final

        state['games'][g.kind]=game
    return SimpleNamespace(id=row.id,version=row.version,state=state)
async def save_game(db,mid,kind,game):
    gid=(await query(db,'SELECT id FROM bowling_games WHERE match_id=:mid AND kind=:kind',mid=mid,kind=kind)).scalar_one()
    for table in ('bowling_lineups','bowling_opponent_scores'):
        await query(db,f'DELETE FROM {table} WHERE game_id=:id',id=gid)
    for slot,name in enumerate(game['lineup']):
        if name is not None: await query(db,'INSERT INTO bowling_lineups VALUES (:id,:slot,:name)',id=gid,slot=slot,name=name)
    for slot,pins in enumerate(game['opponent']):
        if pins is not None: await query(db,'INSERT INTO bowling_opponent_scores VALUES (:id,:slot,:pins)',id=gid,slot=slot,pins=pins)
    for c in (await query(db,'SELECT id,side,slot FROM bowling_scorecards WHERE game_id=:id',id=gid)).all():
        if not kind.startswith('baker') and c.side == 'home':
            await query(
                db,
                "UPDATE bowling_scorecards "
                "SET manual_final=:final WHERE id=:id",
                final=game['home_finals'][c.slot],
                id=c.id
            )

        await query(db,'DELETE FROM bowling_rolls WHERE scorecard_id=:id',id=c.id)
        for pos,pins in enumerate(game['rolls'][c.side][c.slot]):
            await query(db,'INSERT INTO bowling_rolls VALUES (:id,:pos,:pins)',id=c.id,pos=pos,pins=pins)
    await query(db,'UPDATE bowling_matches SET version=version+1 WHERE id=:id',id=mid)
