from alembic import op
import sqlalchemy as sa
revision='20261208_0045'
down_revision='20261207_0044'
branch_labels=None
depends_on=None

def upgrade():
    for statement in '''CREATE TABLE bowling_teams (id uuid PRIMARY KEY, club_id uuid NOT NULL REFERENCES clubs(id), name varchar(100) NOT NULL, short_name varchar(30) NOT NULL, logo_url varchar(500), primary_color varchar(7), secondary_color varchar(7));
CREATE TABLE bowling_players (id uuid PRIMARY KEY, team_id uuid NOT NULL REFERENCES bowling_teams(id), name varchar(100) NOT NULL, active boolean NOT NULL DEFAULT true, default_slot integer CHECK(default_slot BETWEEN 0 AND 4), UNIQUE(team_id,default_slot));
ALTER TABLE bowling_matches ADD COLUMN team_id uuid REFERENCES bowling_teams(id), ADD COLUMN visitor_labels varchar(8) NOT NULL DEFAULT 'numeric' CHECK(visitor_labels IN ('numeric','alpha'));
CREATE TABLE bowling_match_players (id uuid PRIMARY KEY, match_id uuid NOT NULL REFERENCES bowling_matches(id) ON DELETE CASCADE, name varchar(100) NOT NULL);
CREATE TABLE bowling_assignments (game_id uuid NOT NULL REFERENCES bowling_games(id) ON DELETE CASCADE, slot integer NOT NULL CHECK(slot BETWEEN 0 AND 4), effective_frame integer NOT NULL CHECK(effective_frame BETWEEN 1 AND 10), player_id uuid NOT NULL REFERENCES bowling_match_players(id) ON DELETE CASCADE, PRIMARY KEY(game_id,slot,effective_frame));'''.split(';'):
        if statement.strip(): op.execute(statement)
def downgrade():
    for statement in 'DROP TABLE bowling_assignments; DROP TABLE bowling_match_players; ALTER TABLE bowling_matches DROP COLUMN visitor_labels, DROP COLUMN team_id; DROP TABLE bowling_players; DROP TABLE bowling_teams;'.split(';'):
        if statement.strip(): op.execute(statement)
