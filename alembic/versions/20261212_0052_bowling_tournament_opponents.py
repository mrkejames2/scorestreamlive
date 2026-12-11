"""B10-C-HF3 independent tournament opponent scoring."""

from alembic import op

revision = "20261212_0052"
down_revision = "20261212_0051"
branch_labels = None
depends_on = None

def upgrade():
    op.execute("""
        CREATE TABLE bowling_tournament_opponent_rolls (
            game_id UUID NOT NULL
                REFERENCES bowling_tournament_games(id)
                ON DELETE CASCADE,
            position INTEGER NOT NULL
                CHECK(position BETWEEN 0 AND 20),
            pins INTEGER NOT NULL
                CHECK(pins BETWEEN 0 AND 10),
            PRIMARY KEY(game_id, position)
        )
    """)

def downgrade():
    raise RuntimeError(
        "Downgrade blocked to preserve opponent scores"
    )
