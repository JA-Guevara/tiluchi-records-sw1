from fastapi import APIRouter, Depends

from tiluchi.asistente_creativo.contenedor import servicio_sugerir_contenido
from tiluchi.asistente_creativo.features.sugerir_contenido.schemas import (
    EscenaPropuestaSalida,
    IdeasGuionSalida,
    PedirIdeasGuionEntrada,
    PedirPublicacionEntrada,
    PublicacionSugeridaSalida,
)
from tiluchi.asistente_creativo.features.sugerir_contenido.service import (
    ServicioSugerirContenido,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Asistente Creativo"])


@router.post(
    "/proyectos/{proyecto_id}/asistente/ideas-guion",
    response_model=IdeasGuionSalida,
)
def proponer_ideas_guion(
    proyecto_id: str,
    datos: PedirIdeasGuionEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioSugerirContenido = Depends(servicio_sugerir_contenido),
) -> IdeasGuionSalida:
    escenas, proveedor = servicio.proponer_ideas_guion(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        tematica=datos.tematica,
        estilo_visual=datos.estilo_visual,
        cantidad_escenas=datos.cantidad_escenas,
    )
    return IdeasGuionSalida(
        proyecto_id=proyecto_id,
        estilo_visual=datos.estilo_visual,
        proveedor=proveedor,
        escenas=[
            EscenaPropuestaSalida(
                titulo=e.titulo,
                descripcion=e.descripcion,
                prompt_visual=e.prompt_visual,
                movimiento=e.movimiento,
            )
            for e in escenas
        ],
    )


@router.post(
    "/proyectos/{proyecto_id}/asistente/publicacion",
    response_model=PublicacionSugeridaSalida,
)
def sugerir_publicacion(
    proyecto_id: str,
    datos: PedirPublicacionEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioSugerirContenido = Depends(servicio_sugerir_contenido),
) -> PublicacionSugeridaSalida:
    res = servicio.sugerir_publicacion(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        plataforma=datos.plataforma,
        genero_musical=datos.genero_musical,
        notas=datos.notas,
    )
    return PublicacionSugeridaSalida(
        proyecto_id=proyecto_id,
        titulo=res.titulo,
        descripcion=res.descripcion,
        etiquetas=res.etiquetas,
        proveedor=res.proveedor,
    )
