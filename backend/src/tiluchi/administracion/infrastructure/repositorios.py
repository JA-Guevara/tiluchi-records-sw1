"""Repositorios SQLAlchemy de administracion."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.administracion.domain.entidades import LimitesUsuario, RegistroAuditoria
from tiluchi.administracion.infrastructure.mapeadores import (
    auditoria_desde_orm,
    limites_desde_orm,
)
from tiluchi.administracion.infrastructure.orm import (
    LimitesUsuarioORM,
    RegistroAuditoriaORM,
)


class RepositorioLimitesSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def buscar_por_usuario(self, usuario_id: str) -> LimitesUsuario | None:
        with self._fabrica() as db:
            fila = db.get(LimitesUsuarioORM, usuario_id)
            return limites_desde_orm(fila) if fila else None

    def guardar(self, limites: LimitesUsuario) -> LimitesUsuario:
        with self._fabrica() as db:
            ahora = limites.actualizado_en or datetime.now(timezone.utc)
            fila = db.get(LimitesUsuarioORM, limites.usuario_id)
            if fila is None:
                fila = LimitesUsuarioORM(
                    user_id=limites.usuario_id,
                    max_file_size_mb=limites.max_tamano_mb,
                    max_duration_seconds=limites.max_duracion_segundos,
                    max_concurrent_jobs=limites.max_procesos_simultaneos,
                    updated_at=ahora,
                )
                db.add(fila)
            else:
                fila.max_file_size_mb = limites.max_tamano_mb
                fila.max_duration_seconds = limites.max_duracion_segundos
                fila.max_concurrent_jobs = limites.max_procesos_simultaneos
                fila.updated_at = ahora
            db.commit()
            db.refresh(fila)
            return limites_desde_orm(fila)


class RepositorioAuditoriaSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def registrar(self, entrada: RegistroAuditoria) -> RegistroAuditoria:
        with self._fabrica() as db:
            fila = RegistroAuditoriaORM(
                id=entrada.id,
                event_name=entrada.evento,
                user_id=entrada.usuario_id,
                resource_type=entrada.recurso_tipo,
                resource_id=entrada.recurso_id,
                payload_json=dict(entrada.datos),
                created_at=entrada.creado_en or datetime.now(timezone.utc),
            )
            db.add(fila)
            db.commit()
            db.refresh(fila)
            return auditoria_desde_orm(fila)

    def listar(
        self,
        *,
        usuario_id: str | None = None,
        evento: str | None = None,
        offset: int = 0,
        limite: int = 50,
    ) -> tuple[list[RegistroAuditoria], int]:
        with self._fabrica() as db:
            stmt = select(RegistroAuditoriaORM)
            count_stmt = select(func.count()).select_from(RegistroAuditoriaORM)
            if usuario_id:
                stmt = stmt.where(RegistroAuditoriaORM.user_id == usuario_id)
                count_stmt = count_stmt.where(RegistroAuditoriaORM.user_id == usuario_id)
            if evento:
                patron = f"%{evento.strip()}%"
                stmt = stmt.where(RegistroAuditoriaORM.event_name.like(patron))
                count_stmt = count_stmt.where(RegistroAuditoriaORM.event_name.like(patron))
            total = int(db.scalar(count_stmt) or 0)
            filas = db.scalars(
                stmt.order_by(RegistroAuditoriaORM.created_at.desc())
                .offset(offset)
                .limit(limite)
            ).all()
            return [auditoria_desde_orm(f) for f in filas], total
