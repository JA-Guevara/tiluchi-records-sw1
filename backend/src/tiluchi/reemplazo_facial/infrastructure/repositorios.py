"""Repositorio SQLAlchemy de consentimientos faciales."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.reemplazo_facial.domain.entidades import ConsentimientoFacial
from tiluchi.reemplazo_facial.infrastructure.mapeadores import consentimiento_desde_orm
from tiluchi.reemplazo_facial.infrastructure.orm import ConsentimientoFacialORM


class RepositorioConsentimientosSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def buscar_por_id(self, consentimiento_id: str) -> ConsentimientoFacial | None:
        with self._fabrica() as db:
            fila = db.get(ConsentimientoFacialORM, consentimiento_id)
            return consentimiento_desde_orm(fila) if fila else None

    def listar_por_proyecto(self, proyecto_id: str) -> list[ConsentimientoFacial]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(ConsentimientoFacialORM)
                .where(ConsentimientoFacialORM.project_id == proyecto_id)
                .order_by(ConsentimientoFacialORM.created_at.desc())
            ).all()
            return [consentimiento_desde_orm(f) for f in filas]

    def listar_por_usuario(self, usuario_id: str) -> list[ConsentimientoFacial]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(ConsentimientoFacialORM)
                .where(ConsentimientoFacialORM.user_id == usuario_id)
                .order_by(ConsentimientoFacialORM.created_at.desc())
            ).all()
            return [consentimiento_desde_orm(f) for f in filas]

    def buscar_vigente_en_proyecto(
        self, proyecto_id: str, usuario_id: str
    ) -> ConsentimientoFacial | None:
        with self._fabrica() as db:
            fila = db.scalar(
                select(ConsentimientoFacialORM)
                .where(
                    ConsentimientoFacialORM.project_id == proyecto_id,
                    ConsentimientoFacialORM.user_id == usuario_id,
                    ConsentimientoFacialORM.accepted.is_(True),
                    ConsentimientoFacialORM.revoked_at.is_(None),
                )
                .order_by(ConsentimientoFacialORM.created_at.desc())
                .limit(1)
            )
            return consentimiento_desde_orm(fila) if fila else None

    def guardar(self, consentimiento: ConsentimientoFacial) -> ConsentimientoFacial:
        with self._fabrica() as db:
            fila = db.get(ConsentimientoFacialORM, consentimiento.id)
            if fila is None:
                fila = ConsentimientoFacialORM(
                    id=consentimiento.id,
                    project_id=consentimiento.proyecto_id,
                    user_id=consentimiento.usuario_id,
                    accepted=consentimiento.aceptado,
                    consent_text=consentimiento.texto_consentimiento,
                    ip_address=consentimiento.ip,
                    user_agent=consentimiento.user_agent,
                    related_asset_ids=list(consentimiento.activos_asociados),
                    revoked_at=consentimiento.revocado_en,
                    created_at=consentimiento.creado_en or datetime.now(),
                )
                db.add(fila)
            else:
                fila.related_asset_ids = list(consentimiento.activos_asociados)
                fila.revoked_at = consentimiento.revocado_en
            db.commit()
            db.refresh(fila)
            return consentimiento_desde_orm(fila)

    def agregar_activos_asociados(
        self, consentimiento_id: str, activo_ids: list[str]
    ) -> None:
        with self._fabrica() as db:
            fila = db.get(ConsentimientoFacialORM, consentimiento_id)
            if fila is None:
                return
            actuales = list(fila.related_asset_ids or [])
            combinados = list(dict.fromkeys([*actuales, *activo_ids]))
            fila.related_asset_ids = combinados
            db.commit()

    def marcar_revocado(self, consentimiento_id: str, momento: datetime) -> None:
        with self._fabrica() as db:
            fila = db.get(ConsentimientoFacialORM, consentimiento_id)
            if fila is not None:
                fila.revoked_at = momento
                db.commit()

    def eliminar_de_usuario(self, usuario_id: str) -> int:
        with self._fabrica() as db:
            res = db.execute(
                delete(ConsentimientoFacialORM).where(
                    ConsentimientoFacialORM.user_id == usuario_id
                )
            )
            db.commit()
            return int(res.rowcount or 0)
