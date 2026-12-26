"""add embeddings

Revision ID: 05509a9998c2
Revises: 6b9a49da2f71
Create Date: 2026-12-26 01:02:06.199034

"""
from pgvector.sqlalchemy import Vector
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '05509a9998c2'
down_revision: Union[str, Sequence[str], None] = '6b9a49da2f71'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column("chunks", sa.Column("embedding", Vector(768), nullable=True))


def downgrade() -> None:
    op.drop_column("chunks", "embedding")