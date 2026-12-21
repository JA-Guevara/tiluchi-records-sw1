from fastapi import APIRouter, Depends, Query

from tiluchi.proyectos_estudio.contenedor import servicio_gestionar_proyectos
from tiluchi.proyectos_estudio.features.gestionar_proyectos.schemas import (
    ActualizarProyectoEntrada,
    CrearProyectoEntrada,
    EliminarProyectoSalida,
    ListaProyectosSalida,
    OrdenProyectos,
    ProyectoSalida,
)
from tiluchi.proyectos_estudio.features.gestionar_proyectos.service import (
    ServicioGestionarProyectos,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/proyectos", tags=["Proyectos"])


def _a_salida(p: object) -> ProyectoSalida:
    return ProyectoSalida(
        id=getattr(p, "id"),
        usuario_id=getattr(p, "usuario_id"),
        titulo=getattr(p, "titulo"),
        descripcion=getattr(p, "descripcion"),
        portada_activo_id=getattr(p, "portada_activo_id"),
        creado_en=getattr(p, "creado_en"),
        actualizado_en=getattr(p, "actualizado_en"),
    )


@router.post("", response_model=ProyectoSalida, status_code=201)
def crear_proyecto(
    datos: CrearProyectoEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarProyectos = Depends(servicio_gestionar_proyectos),
) -> ProyectoSalida:
    proyecto = servicio.crear(
        usuario_id=usuario.id,
        titulo=datos.titulo,
        descripcion=datos.descripcion,
    )
    return _a_salida(proyecto)


@router.get("", response_model=ListaProyectosSalida)
def listar_proyectos(
    q: str | None = Query(default=None, max_length=120),
    ordenar_por: OrdenProyectos = Query(default="actualizado_desc"),
    tipo_resultado: str | None = Query(default=None, max_length=64),
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=20, ge=1, le=100),
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarProyectos = Depends(servicio_gestionar_proyectos),
) -> ListaProyectosSalida:
    res = servicio.listar(
        usuario.id,
        busqueda=q,
        ordenar_por=ordenar_por,
        tipo_resultado=tipo_resultado,
        pagina=pagina,
        tamano=tamano,
    )
    return ListaProyectosSalida(
        items=[_a_salida(p) for p in res.items],
        total=res.total,
        pagina=res.pagina,
        tamano=res.tamano,
    )


@router.get("/{proyecto_id}", response_model=ProyectoSalida)
def obtener_proyecto(
    proyecto_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarProyectos = Depends(servicio_gestionar_proyectos),
) -> ProyectoSalida:
    return _a_salida(servicio.obtener_propio(proyecto_id, usuario.id))


@router.patch("/{proyecto_id}", response_model=ProyectoSalida)
def actualizar_proyecto(
    proyecto_id: str,
    datos: ActualizarProyectoEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarProyectos = Depends(servicio_gestionar_proyectos),
) -> ProyectoSalida:
    campos_enviados = datos.model_fields_set
    proyecto = servicio.actualizar(
        proyecto_id,
        usuario.id,
        titulo=datos.titulo,
        descripcion=datos.descripcion,
        portada_activo_id=datos.portada_activo_id,
        actualizar_portada="portada_activo_id" in campos_enviados,
    )
    return _a_salida(proyecto)


@router.delete("/{proyecto_id}", response_model=EliminarProyectoSalida)
def eliminar_proyecto(
    proyecto_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarProyectos = Depends(servicio_gestionar_proyectos),
) -> EliminarProyectoSalida:
    servicio.eliminar(proyecto_id, usuario.id)
    return EliminarProyectoSalida(mensaje="Proyecto eliminado correctamente.")
