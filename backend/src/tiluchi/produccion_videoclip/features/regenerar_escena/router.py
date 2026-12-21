from fastapi import APIRouter, Depends

from tiluchi.produccion_videoclip.contenedor import servicio_regenerar_escena
from tiluchi.produccion_videoclip.features.regenerar_escena.schemas import (
    RegenerarEscenaEntrada,
    RegenerarEscenaSalida,
)
from tiluchi.produccion_videoclip.features.regenerar_escena.service import (
    ServicioRegenerarEscena,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Producción Videoclip"])


@router.post(
    "/proyectos/{proyecto_id}/videoclip/{proceso_id}/escenas/{indice}/regenerar",
    response_model=RegenerarEscenaSalida,
)
def regenerar_escena_videoclip(
    proyecto_id: str,
    proceso_id: str,
    indice: int,
    datos: RegenerarEscenaEntrada | None = None,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioRegenerarEscena = Depends(servicio_regenerar_escena),
) -> RegenerarEscenaSalida:
    res = servicio.ejecutar(
        proyecto_id=proyecto_id,
        proceso_id=proceso_id,
        indice=indice,
        usuario_id=usuario.id,
        prompt_visual=datos.prompt_visual if datos else None,
        semilla=datos.semilla if datos else None,
        imagen_propia_activo_id=datos.imagen_propia_activo_id if datos else None,
    )
    return RegenerarEscenaSalida(
        proceso_id=res.proceso_id,
        indice=res.indice,
        imagen_activo_id=res.imagen_activo_id,
        semilla=res.semilla,
        escena=res.escena,
        mensaje=f"Escena {indice + 1} actualizada correctamente.",
    )
