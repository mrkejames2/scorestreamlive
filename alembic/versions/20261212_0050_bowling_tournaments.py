"""B10-A isolated Baker tournament foundation."""
from alembic import op
revision='20261212_0050'
down_revision='20261209_0049'
branch_labels=None
depends_on=None

def upgrade():
    op.execute('''CREATE TABLE bowling_tournaments (
      id UUID PRIMARY KEY, club_id UUID NOT NULL REFERENCES clubs(id) ON DELETE RESTRICT,
      team_id UUID NOT NULL REFERENCES bowling_teams(id) ON DELETE RESTRICT,
      name VARCHAR(120) NOT NULL, home VARCHAR(100) NOT NULL, event_date DATE NOT NULL,
      format VARCHAR(40) NOT NULL DEFAULT 'bakers_dozen', qualifying_games INTEGER NOT NULL CHECK(qualifying_games BETWEEN 1 AND 100),
      win_bonus INTEGER NOT NULL CHECK(win_bonus>=0), tie_bonus INTEGER NOT NULL CHECK(tie_bonus>=0),
      qualifying_cut INTEGER NOT NULL CHECK(qualifying_cut>0), version INTEGER NOT NULL DEFAULT 1,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now())''')
    op.execute('CREATE INDEX ix_bowling_tournaments_club ON bowling_tournaments(club_id)')
    op.execute('''CREATE TABLE bowling_tournament_players (
      id UUID PRIMARY KEY, tournament_id UUID NOT NULL REFERENCES bowling_tournaments(id) ON DELETE CASCADE,
      name VARCHAR(100) NOT NULL, UNIQUE(tournament_id,id))''')
    op.execute('''CREATE TABLE bowling_tournament_games (
      id UUID PRIMARY KEY, tournament_id UUID NOT NULL REFERENCES bowling_tournaments(id) ON DELETE CASCADE,
      stage VARCHAR(30) NOT NULL CHECK(stage IN ('qualifying','quarterfinal','semifinal','stepladder','championship')),
      number INTEGER NOT NULL CHECK(number>0), opponent VARCHAR(100), opponent_final INTEGER CHECK(opponent_final BETWEEN 0 AND 300),
      manual_final INTEGER CHECK(manual_final BETWEEN 0 AND 300), outcome VARCHAR(4) CHECK(outcome IN ('win','loss','tie')),
      UNIQUE(tournament_id,stage,number), UNIQUE(tournament_id,id))''')
    op.execute('''CREATE TABLE bowling_tournament_assignments (
      tournament_id UUID NOT NULL, game_id UUID NOT NULL, slot INTEGER NOT NULL CHECK(slot BETWEEN 0 AND 4),
      effective_frame INTEGER NOT NULL CHECK(effective_frame BETWEEN 1 AND 10), player_id UUID NOT NULL,
      PRIMARY KEY(game_id,slot,effective_frame),
      FOREIGN KEY(tournament_id,game_id) REFERENCES bowling_tournament_games(tournament_id,id) ON DELETE CASCADE,
      FOREIGN KEY(tournament_id,player_id) REFERENCES bowling_tournament_players(tournament_id,id) ON DELETE CASCADE)''')
    op.execute('''CREATE TABLE bowling_tournament_rolls (
      game_id UUID NOT NULL REFERENCES bowling_tournament_games(id) ON DELETE CASCADE,
      position INTEGER NOT NULL CHECK(position BETWEEN 0 AND 20), pins INTEGER NOT NULL CHECK(pins BETWEEN 0 AND 10), PRIMARY KEY(game_id,position))''')
    op.execute('''CREATE TABLE bowling_tournament_state (
      tournament_id UUID PRIMARY KEY REFERENCES bowling_tournaments(id) ON DELETE CASCADE,
      active_game UUID NOT NULL, broadcast_mode VARCHAR(20) NOT NULL DEFAULT 'hidden' CHECK(broadcast_mode IN ('hidden','live','summary')),
      standing INTEGER CHECK(standing>0), FOREIGN KEY(tournament_id,active_game) REFERENCES bowling_tournament_games(tournament_id,id) ON DELETE CASCADE)''')

def downgrade():
    raise RuntimeError('Downgrade blocked to preserve tournament records')
