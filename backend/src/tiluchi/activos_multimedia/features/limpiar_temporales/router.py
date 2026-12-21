from fastapi import APIRouter, Depends

from tiluchi.activos_multimedia.contenedor import servicio_limpiar_temporales
from tiluchi.activos_multimedia.features.limpiar_temporales.schemas import (
    LimpiarHuerfanosEntrada,
    LimpiarHuerfanosSalida,
)
from tiluchi.activos_multimedia.features.limpiar_temporales.service import (
    ServicioLimpiarTemporales,
)
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, requerir_admin

router = APIRouter(tags=["Activos Multimedia"])


@router.post("/activos/limpiar-huerfanos", response_model=LimpiarHuerfanosSalida)
def limpiar_activos_huerfanos(
    datos: LimpiarHuerfanosEntrada | None = None,
    _admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioLimpiarTemporales = Depends(servicio_limpiar_temporales),
) -> LimpiarHuerfanosSalida:
    minutos = datos.antiguedad_minutos if datos else 60
    cantidad = servicio.limpiar_huerfanos(antiguedad_minutos=minutos)
    return LimpiarHuerfanosSalida(
        eliminados=cantidad,
        mensaje=f"Se limpiaron {cantidad} subida(s) huérfana(s).",
    )
