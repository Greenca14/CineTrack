"""add series and extra film metadata

Revision ID: b7c1d2e3f4a5
Revises: a409ad457d59
Create Date: 2026-11-22 16:25:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7c1d2e3f4a5"
down_revision: Union[str, Sequence[str], None] = "a409ad457d59"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("films") as batch:
        batch.add_column(
            sa.Column(
                "is_series",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )
        batch.add_column(sa.Column("episodes", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("episode_runtime", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("year_end", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("countries", sa.JSON(), nullable=True))
        batch.add_column(sa.Column("age_rating", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("votes_kp", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("imdb_id", sa.String(length=20), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("films") as batch:
        batch.drop_column("imdb_id")
        batch.drop_column("votes_kp")
        batch.drop_column("age_rating")
        batch.drop_column("countries")
        batch.drop_column("year_end")
        batch.drop_column("episode_runtime")
        batch.drop_column("episodes")
        batch.drop_column("is_series")
