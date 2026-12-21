"""Repositorio SQLAlchemy de activos_multimedia."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.activos_multimedia.domain.entidades import ActivoMultimedia
from tiluchi.activos_multimedia.infrastructure.mapeadores import activo_desde_orm
from tiluchi.activos_multimedia.infrastructure.orm import ActivoMultimediaORM
from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)


class RepositorioActivosSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def buscar_por_id(self, activo_id: str) -> ActivoMultimedia | None:
        with self._fabrica() as db:
            fila = db.get(ActivoMultimediaORM, activo_id)
            return activo_desde_orm(fila) if fila else None

    def listar_por_proyecto(
        self,
        proyecto_id: str,
        *,
        origen: MediaAssetOrigin | None = None,
        tipo: MediaAssetKind | None = None,
    ) -> list[ActivoMultimedia]:
        with self._fabrica() as db:
            stmt = select(ActivoMultimediaORM).where(
                ActivoMultimediaORM.project_id == proyecto_id
            )
            if origen is not None:
                stmt = stmt.where(ActivoMultimediaORM.origin == origen.value)
            if tipo is not None:
                stmt = stmt.where(ActivoMultimediaORM.kind == tipo.value)
            filas = db.scalars(stmt.order_by(ActivoMultimediaORM.created_at.desc())).all()
            return [activo_desde_orm(f) for f in filas]

    def listar_huerfanos_antes_de(self, limite_fecha: datetime) -> list[ActivoMultimedia]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(ActivoMultimediaORM).where(
                    ActivoMultimediaORM.status == MediaAssetStatus.UPLOADING.value,
                    ActivoMultimediaORM.created_at < limite_fecha,
                )
            ).all()
            return [activo_desde_orm(f) for f in filas]

    def listar_recientes_generados(
        self, usuario_id: str, limite: int = 10
    ) -> list[ActivoMultimedia]:
        entregas_finales = (
            MediaAssetKind.FINAL_VIDEOCLIP.value,
            MediaAssetKind.KARAOKE_VIDEO.value,
            MediaAssetKind.KARAOKE_PERFORMANCE_VIDEO.value,
            MediaAssetKind.FINAL_MIX.value,
            MediaAssetKind.FACE_SWAP_RESULT_VIDEO.value,
            MediaAssetKind.INSTRUMENTAL_STEM.value,
            MediaAssetKind.VOCAL_STEM.value,
        )
        with self._fabrica() as db:
            filas = db.scalars(
                select(ActivoMultimediaORM)
                .where(
                    ActivoMultimediaORM.user_id == usuario_id,
                    ActivoMultimediaORM.origin == MediaAssetOrigin.GENERATED.value,
                    ActivoMultimediaORM.status == MediaAssetStatus.READY.value,
                    ActivoMultimediaORM.kind.in_(entregas_finales),
                )
                .order_by(ActivoMultimediaORM.created_at.desc())
                .limit(limite)
            ).all()
            return [activo_desde_orm(f) for f in filas]

    def contar_por_proyectos(self, proyecto_ids: list[str]) -> dict[str, int]:
        if not proyecto_ids:
            return {}
        with self._fabrica() as db:
            filas = db.execute(
                select(ActivoMultimediaORM.project_id, func.count())
                .where(
                    ActivoMultimediaORM.project_id.in_(proyecto_ids),
                    ActivoMultimediaORM.status == MediaAssetStatus.READY.value,
                )
                .group_by(ActivoMultimediaORM.project_id)
            ).all()
            return {str(pid): int(cnt) for pid, cnt in filas}

    def proyectos_con_tipo(self, usuario_id: str, tipo: MediaAssetKind) -> set[str]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(ActivoMultimediaORM.project_id)
                .where(
                    ActivoMultimediaORM.user_id == usuario_id,
                    ActivoMultimediaORM.kind == tipo.value,
                    ActivoMultimediaORM.status == MediaAssetStatus.READY.value,
                )
                .distinct()
            ).all()
            return set(filas)

    def contar_referencias_clave(self, clave_objeto: str) -> int:
        with self._fabrica() as db:
            total = db.scalar(
                select(func.count())
                .select_from(ActivoMultimediaORM)
                .where(ActivoMultimediaORM.object_key == clave_objeto)
            )
            return int(total or 0)

    def guardar(self, activo: ActivoMultimedia) -> ActivoMultimedia:
        with self._fabrica() as db:
            fila = db.get(ActivoMultimediaORM, activo.id)
            if fila is None:
                fila = ActivoMultimediaORM(
                    id=activo.id,
                    project_id=activo.proyecto_id,
                    user_id=activo.usuario_id,
                    kind=activo.tipo.value,
                    origin=activo.origen.value,
                    status=activo.estado.value,
                    file_name=activo.nombre_archivo,
                    mime_type=activo.tipo_mime,
                    object_key=activo.clave_objeto,
                    size_bytes=activo.tamano_bytes,
                    duration_seconds=activo.duracion_segundos,
                    metadata_json=dict(activo.metadatos),
                    created_at=activo.creado_en,
                    updated_at=activo.actualizado_en,
                )
                db.add(fila)
            else:
                fila.status = activo.estado.value
                fila.file_name = activo.nombre_archivo
                fila.mime_type = activo.tipo_mime
                fila.size_bytes = activo.tamano_bytes
                fila.duration_seconds = activo.duracion_segundos
                fila.metadata_json = dict(activo.metadatos)
                fila.updated_at = activo.actualizado_en
            db.commit()
            db.refresh(fila)
            return activo_desde_orm(fila)

    def eliminar(self, activo_id: str) -> None:
        with self._fabrica() as db:
            fila = db.get(ActivoMultimediaORM, activo_id)
            if fila is not None:
                db.delete(fila)
                db.commit()
