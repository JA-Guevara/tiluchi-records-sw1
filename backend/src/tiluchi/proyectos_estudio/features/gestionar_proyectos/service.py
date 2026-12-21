"""Casos de uso RF-11 + RF-13 + RF-14: CRUD, búsqueda/filtro/orden y portada de proyectos."""

from __future__ import annotations

from tiluchi.proyectos_estudio.domain.entidades import Proyecto, validar_titulo_proyecto
from tiluchi.proyectos_estudio.domain.puertos import (
    LimpiadorProyectoPort,
    ProveedorMetricasDashboardPort,
    RepositorioProyectosPort,
)
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort
from tiluchi.shared.domain.tipos import Pagina, ParametrosPagina, nuevo_id


class ServicioGestionarProyectos:
    def __init__(
        self,
        *,
        proyectos: RepositorioProyectosPort,
        reloj: RelojPort,
        bus: BusEventosPort,
        metricas: ProveedorMetricasDashboardPort | None = None,
        limpiador: LimpiadorProyectoPort | None = None,
    ) -> None:
        self._proyectos = proyectos
        self._reloj = reloj
        self._bus = bus
        self._metricas = metricas
        self._limpiador = limpiador

    def crear(
        self,
        *,
        usuario_id: str,
        titulo: str,
        descripcion: str | None = None,
    ) -> Proyecto:
        ahora = self._reloj.ahora()
        proyecto = Proyecto(
            id=nuevo_id(),
            usuario_id=usuario_id,
            titulo=validar_titulo_proyecto(titulo),
            descripcion=descripcion.strip() if descripcion else None,
            portada_activo_id=None,
            creado_en=ahora,
            actualizado_en=ahora,
        )
        guardado = self._proyectos.guardar(proyecto)
        self._bus.publicar(
            EventoDominio(
                nombre="proyectos.creado",
                usuario_id=usuario_id,
                recurso_tipo="proyecto",
                recurso_id=guardado.id,
                datos={"titulo": guardado.titulo},
            )
        )
        return guardado

    def listar(
        self,
        usuario_id: str,
        *,
        busqueda: str | None = None,
        ordenar_por: str = "actualizado_desc",
        tipo_resultado: str | None = None,
        pagina: int = 1,
        tamano: int = 20,
    ) -> Pagina[Proyecto]:
        pag = ParametrosPagina(pagina=pagina, tamano=tamano)
        ids_permitidos: set[str] | None = None
        if tipo_resultado and self._metricas is not None:
            ids_permitidos = self._metricas.proyectos_con_tipo_resultado(
                usuario_id, tipo_resultado
            )
        items, total = self._proyectos.listar_de_usuario(
            usuario_id,
            busqueda=busqueda,
            ordenar_por=ordenar_por,
            ids_permitidos=ids_permitidos,
            offset=pag.offset,
            limite=pag.limite,
        )
        return Pagina(items=items, total=total, pagina=pag.pagina, tamano=pag.limite)

    def obtener_propio(self, proyecto_id: str, usuario_id: str) -> Proyecto:
        proyecto = self._proyectos.buscar_por_id(proyecto_id)
        if proyecto is None:
            raise NotFoundError("Proyecto no encontrado.", code="PROJECT_NOT_FOUND")
        if proyecto.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre este proyecto.", code="PROJECT_FORBIDDEN")
        return proyecto

    def actualizar(
        self,
        proyecto_id: str,
        usuario_id: str,
        *,
        titulo: str | None = None,
        descripcion: str | None = None,
        portada_activo_id: str | None = None,
        actualizar_portada: bool = False,
    ) -> Proyecto:
        proyecto = self.obtener_propio(proyecto_id, usuario_id)
        if titulo is not None:
            proyecto.titulo = validar_titulo_proyecto(titulo)
        if descripcion is not None:
            proyecto.descripcion = descripcion.strip() or None
        if actualizar_portada:
            proyecto.portada_activo_id = portada_activo_id
        proyecto.actualizado_en = self._reloj.ahora()
        return self._proyectos.guardar(proyecto)

    def eliminar(self, proyecto_id: str, usuario_id: str) -> None:
        proyecto = self.obtener_propio(proyecto_id, usuario_id)
        if self._limpiador is not None:
            self._limpiador.limpiar_proyecto(proyecto.id)
        self._proyectos.eliminar(proyecto.id)
        self._bus.publicar(
            EventoDominio(
                nombre="proyectos.eliminado",
                usuario_id=usuario_id,
                recurso_tipo="proyecto",
                recurso_id=proyecto.id,
                datos={"titulo": proyecto.titulo},
            )
        )
