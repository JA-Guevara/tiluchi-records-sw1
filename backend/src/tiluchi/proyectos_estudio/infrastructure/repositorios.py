"""Repositorio SQLAlchemy de proyectos_estudio."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.proyectos_estudio.domain.entidades import Proyecto
from tiluchi.proyectos_estudio.infrastructure.mapeadores import proyecto_desde_orm
from tiluchi.proyectos_estudio.infrastructure.orm import ProyectoORM


class RepositorioProyectosSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def buscar_por_id(self, proyecto_id: str) -> Proyecto | None:
        with self._fabrica() as db:
            fila = db.get(ProyectoORM, proyecto_id)
            return proyecto_desde_orm(fila) if fila else None

    def listar_de_usuario(
        self,
        usuario_id: str,
        *,
        busqueda: str | None = None,
        ordenar_por: str = "actualizado_desc",
        ids_permitidos: set[str] | None = None,
        offset: int = 0,
        limite: int = 50,
    ) -> tuple[list[Proyecto], int]:
        if ids_permitidos is not None and not ids_permitidos:
            return [], 0
        with self._fabrica() as db:
            stmt = select(ProyectoORM).where(ProyectoORM.user_id == usuario_id)
            count_stmt = (
                select(func.count())
                .select_from(ProyectoORM)
                .where(ProyectoORM.user_id == usuario_id)
            )
            if ids_permitidos is not None:
                stmt = stmt.where(ProyectoORM.id.in_(ids_permitidos))
                count_stmt = count_stmt.where(ProyectoORM.id.in_(ids_permitidos))
            if busqueda and busqueda.strip():
                patron = f"%{busqueda.strip().lower()}%"
                filtro = or_(
                    func.lower(ProyectoORM.title).like(patron),
                    func.lower(func.coalesce(ProyectoORM.description, "")).like(patron),
                )
                stmt = stmt.where(filtro)
                count_stmt = count_stmt.where(filtro)

            orden_mapa = {
                "nombre_asc": ProyectoORM.title.asc(),
                "nombre_desc": ProyectoORM.title.desc(),
                "creado_asc": ProyectoORM.created_at.asc(),
                "creado_desc": ProyectoORM.created_at.desc(),
                "actualizado_asc": ProyectoORM.updated_at.asc(),
                "actualizado_desc": ProyectoORM.updated_at.desc(),
            }
            criterio = orden_mapa.get(ordenar_por, ProyectoORM.updated_at.desc())
            total = int(db.scalar(count_stmt) or 0)
            filas = db.scalars(stmt.order_by(criterio).offset(offset).limit(limite)).all()
            return [proyecto_desde_orm(f) for f in filas], total

    def listar_ids_de_usuario(self, usuario_id: str) -> list[str]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(ProyectoORM.id).where(ProyectoORM.user_id == usuario_id)
            ).all()
            return list(filas)

    def guardar(self, proyecto: Proyecto) -> Proyecto:
        with self._fabrica() as db:
            fila = db.get(ProyectoORM, proyecto.id)
            if fila is None:
                fila = ProyectoORM(
                    id=proyecto.id,
                    user_id=proyecto.usuario_id,
                    title=proyecto.titulo,
                    description=proyecto.descripcion,
                    cover_asset_id=proyecto.portada_activo_id,
                    created_at=proyecto.creado_en,
                    updated_at=proyecto.actualizado_en,
                )
                db.add(fila)
            else:
                fila.title = proyecto.titulo
                fila.description = proyecto.descripcion
                fila.cover_asset_id = proyecto.portada_activo_id
                fila.updated_at = proyecto.actualizado_en
            db.commit()
            db.refresh(fila)
            return proyecto_desde_orm(fila)

    def eliminar(self, proyecto_id: str) -> None:
        with self._fabrica() as db:
            fila = db.get(ProyectoORM, proyecto_id)
            if fila is not None:
                db.delete(fila)
                db.commit()
