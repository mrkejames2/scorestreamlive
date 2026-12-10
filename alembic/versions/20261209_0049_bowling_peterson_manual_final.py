"""B07-A-HF5: Peterson home manual finals."""

from alembic import op
import sqlalchemy as sa

revision = "20261209_0049"
down_revision = "20261209_0048"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "bowling_scorecards",
        sa.Column("manual_final", sa.Integer(), nullable=True)
    )

    op.create_check_constraint(
        "ck_bowling_scorecards_manual_final",
        "bowling_scorecards",
        "manual_final IS NULL OR "
        "(manual_final >= 0 AND manual_final <= 300)"
    )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked to prevent loss of manual scores"
    )
