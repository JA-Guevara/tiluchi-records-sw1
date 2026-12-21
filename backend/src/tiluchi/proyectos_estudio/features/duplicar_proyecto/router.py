from fastapi import APIRouter, Depends

from tiluchi.proyectos_estudio.contenedor import servicio_duplicar_proyecto
from tiluchi.proyectos_estudio.features.duplicar_proyecto.schemas import (
    DuplicarProyectoEntrada,
    DuplicarProyectoSalida,
)
from tiluchi.proyectos_estudio.features.duplicar_proyecto.service import (
    ServicioDuplicarProyecto,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/proyectos", tags=["Proyectos"])


@router.post("/{proyecto_id}/duplicar", response_model=DuplicarProyectoSalida, status_code=201)
def duplicar_proyecto(
    proyecto_id: str,
    datos: DuplicarProyectoEntrada | None = None,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioDuplicarProyecto = Depends(servicio_duplicar_proyecto),
) -> DuplicarProyectoSalida:
    res = servicio.ejecutar(
        proyecto_id,
        usuario.id,
        nuevo_titulo=datos.nuevo_titulo if datos else None,
    )
    return DuplicarProyectoSalida(
        id=res.proyecto.id,
        titulo=res.proyecto.titulo,
        descripcion=res.proyecto.descripcion,
        portada_activo_id=res.proyecto.portada_activo_id,
        activos_referenciados=res.activos_referenciados,
        creado_en=res.proyecto.creado_en,
    )
