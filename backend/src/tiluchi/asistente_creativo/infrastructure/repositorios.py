"""Repositorio SQLAlchemy de conversaciones del asistente creativo."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.asistente_creativo.domain.entidades import (
    ConversacionAsistente,
    MensajeAsistente,
)
from tiluchi.asistente_creativo.infrastructure.mapeadores import (
    conversacion_desde_orm,
    mensaje_desde_orm,
)
from tiluchi.asistente_creativo.infrastructure.orm import (
    ConversacionAsistenteORM,
    MensajeAsistenteORM,
)


class RepositorioConversacionesSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def buscar_por_id(self, conversacion_id: str) -> ConversacionAsistente | None:
        with self._fabrica() as db:
            fila = db.get(ConversacionAsistenteORM, conversacion_id)
            if fila is None:
                return None
            msgs = db.scalars(
                select(MensajeAsistenteORM)
                .where(MensajeAsistenteORM.conversation_id == conversacion_id)
                .order_by(MensajeAsistenteORM.created_at.asc())
            ).all()
            return conversacion_desde_orm(fila, [mensaje_desde_orm(m) for m in msgs])

    def listar_por_proyecto(
        self, usuario_id: str, proyecto_id: str | None
    ) -> list[ConversacionAsistente]:
        with self._fabrica() as db:
            stmt = select(ConversacionAsistenteORM).where(
                ConversacionAsistenteORM.user_id == usuario_id
            )
            if proyecto_id is not None:
                stmt = stmt.where(ConversacionAsistenteORM.project_id == proyecto_id)
            filas = db.scalars(
                stmt.order_by(ConversacionAsistenteORM.updated_at.desc())
            ).all()
            return [conversacion_desde_orm(f) for f in filas]

    def guardar_conversacion(self, conv: ConversacionAsistente) -> ConversacionAsistente:
        with self._fabrica() as db:
            fila = db.get(ConversacionAsistenteORM, conv.id)
            if fila is None:
                fila = ConversacionAsistenteORM(
                    id=conv.id,
                    project_id=conv.proyecto_id,
                    user_id=conv.usuario_id,
                    title=conv.titulo,
                    created_at=conv.creado_en,
                    updated_at=conv.actualizado_en,
                )
                db.add(fila)
            else:
                fila.title = conv.titulo
                fila.updated_at = conv.actualizado_en
            db.commit()
            db.refresh(fila)
            return conversacion_desde_orm(fila, conv.mensajes)

    def agregar_mensaje(self, mensaje: MensajeAsistente) -> MensajeAsistente:
        with self._fabrica() as db:
            fila = MensajeAsistenteORM(
                id=mensaje.id,
                conversation_id=mensaje.conversacion_id,
                role=mensaje.rol,
                content=mensaje.contenido,
                provider=mensaje.proveedor,
                created_at=mensaje.creado_en,
            )
            db.add(fila)
            db.commit()
            db.refresh(fila)
            return mensaje_desde_orm(fila)

    def listar_mensajes(self, conversacion_id: str) -> list[MensajeAsistente]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(MensajeAsistenteORM)
                .where(MensajeAsistenteORM.conversation_id == conversacion_id)
                .order_by(MensajeAsistenteORM.created_at.asc())
            ).all()
            return [mensaje_desde_orm(f) for f in filas]

    def eliminar_conversacion(self, conversacion_id: str) -> None:
        with self._fabrica() as db:
            fila = db.get(ConversacionAsistenteORM, conversacion_id)
            if fila is not None:
                db.delete(fila)
                db.commit()

    def eliminar_de_proyecto(self, proyecto_id: str) -> int:
        with self._fabrica() as db:
            res = db.execute(
                delete(ConversacionAsistenteORM).where(
                    ConversacionAsistenteORM.project_id == proyecto_id
                )
            )
            db.commit()
            return int(res.rowcount or 0)
