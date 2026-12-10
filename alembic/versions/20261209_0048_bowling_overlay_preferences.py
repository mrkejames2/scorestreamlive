"""Persistent bowling overlay preferences."""

from alembic import op

revision = "20261209_0048"
down_revision = "20261209_0047"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE bowling_match_state
        ADD COLUMN scoreboard_position VARCHAR(5)
        NOT NULL DEFAULT 'left'
        CHECK (scoreboard_position IN ('left', 'right'))
    """)

    op.execute("""
        ALTER TABLE bowling_match_state
        ADD COLUMN scoreboard_size VARCHAR(8)
        NOT NULL DEFAULT 'compact'
        CHECK (scoreboard_size IN ('compact', 'standard'))
    """)


def downgrade():
    op.drop_column(
        "bowling_match_state",
        "scoreboard_size"
    )
    op.drop_column(
        "bowling_match_state",
        "scoreboard_position"
    )
