from alembic import op
revision='20261212_0051'
down_revision='20261212_0050'
branch_labels=None
depends_on=None
def upgrade():
    op.execute("ALTER TABLE bowling_tournament_state ADD COLUMN round_results JSONB NOT NULL DEFAULT '{}'::jsonb, ADD COLUMN seed INTEGER CHECK(seed BETWEEN 1 AND 3), ADD COLUMN finished BOOLEAN NOT NULL DEFAULT false")
def downgrade():
    raise RuntimeError('Downgrade blocked to preserve official round results')
