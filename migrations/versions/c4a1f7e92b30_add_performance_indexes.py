"""add performance indexes

Revision ID: c4a1f7e92b30
Revises: 85fee0c4b067
Create Date: 2026-11-28 21:10:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "c4a1f7e92b30"
down_revision: Union[str, Sequence[str], None] = "85fee0c4b067"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_projects_org_created",
        "projects",
        ["organization_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_tasks_project_created",
        "tasks",
        ["project_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_tasks_assignee_id"),
        "tasks",
        ["assignee_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_tasks_assignee_id"), table_name="tasks")
    op.drop_index("ix_tasks_project_created", table_name="tasks")
    op.drop_index("ix_projects_org_created", table_name="projects")