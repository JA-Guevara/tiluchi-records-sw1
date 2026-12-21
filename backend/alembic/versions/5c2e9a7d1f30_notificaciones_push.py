"""Módulo notificaciones: avisos generales, dispositivos push, entregas (outbox) y preferencias.

Copia los avisos de job_notifications a la tabla nueva. job_notifications se conserva sin uso
para no borrar datos; se puede eliminar en una migración posterior.
"""

import sqlalchemy as sa
from alembic import op

revision = "5c2e9a7d1f30"
down_revision = "1ab64c02d8a1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "notifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("link", sa.String(300), nullable=True),
        sa.Column("project_id", sa.String(36), nullable=True),
        sa.Column("job_id", sa.String(36), nullable=True),
        sa.Column("job_status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_notifications_user_read", "notifications", ["user_id", "read_at"])
    op.create_index("ix_notifications_project_id", "notifications", ["project_id"])

    op.create_table(
        "push_devices",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("target", sa.Text(), nullable=False),
        sa.Column("target_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("p256dh", sa.String(200), nullable=True),
        sa.Column("auth", sa.String(100), nullable=True),
        sa.Column("platform", sa.String(30), nullable=True),
        sa.Column("name", sa.String(120), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_push_devices_user_id", "push_devices", ["user_id"])

    op.create_table(
        "push_deliveries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "notification_id", sa.String(36),
            sa.ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column(
            "device_id", sa.String(36),
            sa.ForeignKey("push_devices.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_push_deliveries_notification_id", "push_deliveries", ["notification_id"])
    op.create_index("ix_push_deliveries_device_id", "push_deliveries", ["device_id"])
    op.create_index("ix_push_deliveries_pending", "push_deliveries", ["status", "next_attempt_at"])

    op.create_table(
        "notification_preferences",
        sa.Column(
            "user_id", sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True,
        ),
        sa.Column("push_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("muted_kinds", sa.JSON(), nullable=False),
    )

    if "job_notifications" in sa.inspect(op.get_bind()).get_table_names():
        op.execute(
            """
            INSERT INTO notifications
                (id, user_id, kind, title, body, link, project_id, job_id, job_status, created_at, read_at)
            SELECT n.id, n.user_id,
                CASE n.status WHEN 'COMPLETED' THEN 'PROCESO_COMPLETADO'
                              WHEN 'FAILED' THEN 'PROCESO_FALLIDO'
                              ELSE 'PROCESO_CANCELADO' END,
                CASE n.status WHEN 'COMPLETED' THEN 'Terminó: Proceso'
                              WHEN 'FAILED' THEN 'Falló: Proceso'
                              ELSE 'Cancelado: Proceso' END,
                'Aviso anterior a las notificaciones push.',
                '/proyectos/' || j.project_id || '/procesos?proceso=' || j.id,
                j.project_id, n.job_id, n.status, n.created_at, n.read_at
            FROM job_notifications n
            JOIN jobs j ON j.id = n.job_id
            """
        )


def downgrade():
    op.drop_table("notification_preferences")
    op.drop_table("push_deliveries")
    op.drop_table("push_devices")
    op.drop_table("notifications")
