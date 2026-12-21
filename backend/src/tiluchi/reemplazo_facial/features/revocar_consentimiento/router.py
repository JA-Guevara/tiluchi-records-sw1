from fastapi import APIRouter, Depends

from tiluchi.reemplazo_facial.contenedor import servicio_revocar_consentimiento
from tiluchi.reemplazo_facial.features.revocar_consentimiento.schemas import (
    RevocarConsentimientoSalida,
)
from tiluchi.reemplazo_facial.features.revocar_consentimiento.service import (
    ServicioRevocarConsentimiento,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Reemplazo Facial"])


@router.delete(
    "/proyectos/{proyecto_id}/consentimientos/{consentimiento_id}",
    response_model=RevocarConsentimientoSalida,
)
def revocar_consentimiento(
    proyecto_id: str,
    consentimiento_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioRevocarConsentimiento = Depends(servicio_revocar_consentimiento),
) -> RevocarConsentimientoSalida:
    res = servicio.ejecutar(
        proyecto_id=proyecto_id,
        consentimiento_id=consentimiento_id,
        usuario_id=usuario.id,
    )
    return RevocarConsentimientoSalida(
        consentimiento_id=res.consentimiento_id,
        activos_eliminados=res.activos_eliminados,
        mensaje=(
            f"Consentimiento revocado y {res.activos_eliminados} archivo(s) facial(es) "
            "eliminado(s) permanentemente."
        ),
    )
