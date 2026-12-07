from alembic import op
import sqlalchemy as sa
revision='20261209_0047'
down_revision='20261209_0046'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('bowling_match_state',sa.Column('featured_auto',sa.Boolean(),nullable=False,server_default=sa.true()))

def downgrade():
    op.drop_column('bowling_match_state','featured_auto')
