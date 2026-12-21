"""Avisos persistentes de procesos (RF-64)."""
from alembic import op
import sqlalchemy as sa

revision = "1ab64c02d8a1"
down_revision = "007158be4e4c"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("job_notifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_job_notifications_job_id", "job_notifications", ["job_id"])
    op.create_index("ix_job_notifications_user_id", "job_notifications", ["user_id"])


def downgrade():
    op.drop_table("job_notifications")
