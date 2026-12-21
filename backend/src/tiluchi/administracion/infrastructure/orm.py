"""Modelos ORM SQLAlchemy de administracion (límites por usuario y bitácora de auditoría)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from tiluchi.shared.infrastructure.db.base import Base


class LimitesUsuarioORM(Base):
    __tablename__ = "user_limits"

    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    max_file_size_mb: Mapped[int] = mapped_column(Integer, nullable=False, default=250)
    max_duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=900)
    max_concurrent_jobs: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RegistroAuditoriaORM(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    event_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    resource_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index("ix_audit_logs_created", "created_at"),
    )
