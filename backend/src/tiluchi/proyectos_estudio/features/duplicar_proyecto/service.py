"""Caso de uso RF-15: duplicar proyecto copiando referencias de activos sin duplicar blobs."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.proyectos_estudio.domain.entidades import Proyecto, validar_titulo_proyecto
from tiluchi.proyectos_estudio.domain.puertos import (
    DuplicadorReferenciasProyectoPort,
    RepositorioProyectosPort,
)
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError
from tiluchi.shared.domain.puertos import RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


@dataclass(frozen=True)
class ResultadoDuplicacion:
    proyecto: Proyecto
    activos_referenciados: int


class ServicioDuplicarProyecto:
    def __init__(
        self,
        *,
        proyectos: RepositorioProyectosPort,
        reloj: RelojPort,
        duplicador: DuplicadorReferenciasProyectoPort | None = None,
    ) -> None:
        self._proyectos = proyectos
        self._reloj = reloj
        self._duplicador = duplicador

    def ejecutar(
        self,
        proyecto_id: str,
        usuario_id: str,
        *,
        nuevo_titulo: str | None = None,
    ) -> ResultadoDuplicacion:
        origen = self._proyectos.buscar_por_id(proyecto_id)
        if origen is None:
            raise NotFoundError("Proyecto no encontrado.", code="PROJECT_NOT_FOUND")
        if origen.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre este proyecto.", code="PROJECT_FORBIDDEN")

        titulo = validar_titulo_proyecto(nuevo_titulo or f"{origen.titulo} (copia)")
        ahora = self._reloj.ahora()
        copia = Proyecto(
            id=nuevo_id(),
            usuario_id=usuario_id,
            titulo=titulo,
            descripcion=origen.descripcion,
            portada_activo_id=None,
            creado_en=ahora,
            actualizado_en=ahora,
        )
        copia = self._proyectos.guardar(copia)

        mapa_activos: dict[str, str] = {}
        if self._duplicador is not None:
            mapa_activos = self._duplicador.duplicar_referencias(origen.id, copia.id, usuario_id)
            if origen.portada_activo_id and origen.portada_activo_id in mapa_activos:
                copia.portada_activo_id = mapa_activos[origen.portada_activo_id]
                copia = self._proyectos.guardar(copia)

        return ResultadoDuplicacion(proyecto=copia, activos_referenciados=len(mapa_activos))
