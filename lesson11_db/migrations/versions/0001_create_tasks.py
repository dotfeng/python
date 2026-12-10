"""create tasks

Revision ID: 0001
Revises:
Create Date: 2026-12-11

手写的第一个版本：只有第 7 课 Task 需要的 6 列，没有 notes。
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=8), nullable=False, server_default="todo"),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("due", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('todo', 'doing', 'done')", name="task_status"
        ),
    )
    op.create_index("ix_tasks_status_id", "tasks", ["status", "id"])


def downgrade() -> None:
    op.drop_index("ix_tasks_status_id", table_name="tasks")
    op.drop_table("tasks")
