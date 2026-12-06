"""preserve library status when syncing watched diary entries

Revision ID: c8d9e0f1a2b3
Revises: b7c1d2e3f4a5
Create Date: 2026-11-29 17:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c8d9e0f1a2b3"
down_revision: str | Sequence[str] | None = "b7c1d2e3f4a5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("user_films") as batch:
        batch.add_column(
            sa.Column("status_before_watched", sa.String(length=20), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table("user_films") as batch:
        batch.drop_column("status_before_watched")
