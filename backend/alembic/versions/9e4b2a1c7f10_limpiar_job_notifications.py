"""Elimina la tabla obsoleta job_notifications tras la migración a notifications."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "9e4b2a1c7f10"
down_revision = "5c2e9a7d1f30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if "job_notifications" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_table("job_notifications")


def downgrade() -> None:
    op.create_table(
        "job_notifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "job_id",
            sa.String(36),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_job_notifications_job_id", "job_notifications", ["job_id"])
    op.create_index("ix_job_notifications_user_id", "job_notifications", ["user_id"])
