from alembic import op
revision='20261209_0046'
down_revision='20261208_0045'
branch_labels=None
depends_on=None

def upgrade():
    op.execute("INSERT INTO bowling_scorecards (id,game_id,side,slot) SELECT gen_random_uuid(),g.id,'away',s FROM bowling_games g CROSS JOIN generate_series(0,4) s WHERE g.kind LIKE 'peterson%' ON CONFLICT (game_id,side,slot) DO NOTHING")

def downgrade():
    raise RuntimeError('Downgrade would destroy visitor scores; restore backup instead')
