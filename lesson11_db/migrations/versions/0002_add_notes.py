"""add tasks.notes

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11

SQLite 的 ALTER TABLE 能力很弱（3.35 之前不能 DROP COLUMN，
也不能改约束），所以要用 batch 模式：建新表 → 复制数据 → 换名。
`render_as_batch=True` 只是让 autogenerate 默认这么写，手写时仍要显式用。
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("tasks") as batch:
        batch.add_column(sa.Column("notes", sa.String(length=500), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("tasks") as batch:
        batch.drop_column("notes")
