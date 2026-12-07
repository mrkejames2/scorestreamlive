"""B01 additive normalized bowling persistence."""
from alembic import op
import sqlalchemy as sa
revision='20261207_0044'
down_revision='20261016_0043'
branch_labels=None
depends_on=None

def upgrade():
    def fk(name, target, primary=False):
        return sa.Column(name,sa.Uuid(),sa.ForeignKey(target,ondelete='CASCADE'),primary_key=primary,nullable=False)
    op.create_table('bowling_matches',sa.Column('id',sa.Uuid(),primary_key=True),sa.Column('club_id',sa.Uuid(),sa.ForeignKey('clubs.id',ondelete='RESTRICT'),nullable=False),sa.Column('home',sa.String(100),nullable=False),sa.Column('away',sa.String(100),nullable=False),sa.Column('version',sa.Integer(),nullable=False))
    op.create_index('ix_bowling_matches_club_id','bowling_matches',['club_id'])
    op.create_table('bowling_games',sa.Column('id',sa.Uuid(),primary_key=True),fk('match_id','bowling_matches.id'),sa.Column('kind',sa.String(12),nullable=False),sa.UniqueConstraint('match_id','kind'))
    op.create_table('bowling_lineups',fk('game_id','bowling_games.id',True),sa.Column('slot',sa.Integer(),primary_key=True),sa.Column('name',sa.String(100),nullable=False),sa.CheckConstraint('slot between 0 and 4'))
    op.create_table('bowling_scorecards',sa.Column('id',sa.Uuid(),primary_key=True),fk('game_id','bowling_games.id'),sa.Column('side',sa.String(4),nullable=False),sa.Column('slot',sa.Integer(),nullable=False),sa.UniqueConstraint('game_id','side','slot'),sa.CheckConstraint("side in ('home','away') and slot between 0 and 4"))
    op.create_table('bowling_rolls',fk('scorecard_id','bowling_scorecards.id',True),sa.Column('position',sa.Integer(),primary_key=True),sa.Column('pins',sa.Integer(),nullable=False),sa.CheckConstraint('pins between 0 and 10 and position between 0 and 20'))
    op.create_table('bowling_opponent_scores',fk('game_id','bowling_games.id',True),sa.Column('slot',sa.Integer(),primary_key=True),sa.Column('pins',sa.Integer(),nullable=False),sa.CheckConstraint('pins between 0 and 300 and slot between 0 and 4'))
    op.create_table('bowling_match_state',fk('match_id','bowling_matches.id',True),sa.Column('active_game',sa.String(12),nullable=False,server_default='baker1'),sa.Column('featured_slot',sa.Integer(),nullable=False,server_default='0'),sa.Column('broadcast_mode',sa.String(20),nullable=False,server_default='hidden'))

def downgrade():
    for name in ('bowling_match_state','bowling_opponent_scores','bowling_rolls','bowling_scorecards','bowling_lineups','bowling_games','bowling_matches'):
        op.drop_table(name)
