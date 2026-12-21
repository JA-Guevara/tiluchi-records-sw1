from fastapi import APIRouter, Depends, Request

from tiluchi.reemplazo_facial.contenedor import servicio_registrar_consentimiento
from tiluchi.reemplazo_facial.features.registrar_consentimiento.schemas import (
    ConsentimientoSalida,
    RegistrarConsentimientoEntrada,
    TextoConsentimientoSalida,
)
from tiluchi.reemplazo_facial.features.registrar_consentimiento.service import (
    ServicioRegistrarConsentimiento,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Reemplazo Facial"])


def _a_salida(c: object) -> ConsentimientoSalida:
    return ConsentimientoSalida(
        id=getattr(c, "id"),
        proyecto_id=getattr(c, "proyecto_id"),
        aceptado=getattr(c, "aceptado"),
        vigente=getattr(c, "esta_vigente"),
        texto_consentimiento=getattr(c, "texto_consentimiento"),
        ip=getattr(c, "ip"),
        user_agent=getattr(c, "user_agent"),
        activos_asociados=getattr(c, "activos_asociados"),
        revocado_en=getattr(c, "revocado_en"),
        creado_en=getattr(c, "creado_en"),
    )


@router.get("/consentimientos/texto-oficial", response_model=TextoConsentimientoSalida)
def obtener_texto_consentimiento(
    servicio: ServicioRegistrarConsentimiento = Depends(servicio_registrar_consentimiento),
) -> TextoConsentimientoSalida:
    return TextoConsentimientoSalida(texto_oficial=servicio.texto_oficial())


@router.post(
    "/proyectos/{proyecto_id}/consentimientos",
    response_model=ConsentimientoSalida,
    status_code=201,
)
def registrar_consentimiento(
    proyecto_id: str,
    datos: RegistrarConsentimientoEntrada,
    request: Request,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioRegistrarConsentimiento = Depends(servicio_registrar_consentimiento),
) -> ConsentimientoSalida:
    entidad = servicio.registrar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        aceptado=datos.aceptado,
        texto_consentimiento=datos.texto_consentimiento,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return _a_salida(entidad)


@router.get(
    "/proyectos/{proyecto_id}/consentimientos",
    response_model=list[ConsentimientoSalida],
)
def listar_consentimientos(
    proyecto_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioRegistrarConsentimiento = Depends(servicio_registrar_consentimiento),
) -> list[ConsentimientoSalida]:
    return [_a_salida(c) for c in servicio.listar_de_proyecto(proyecto_id, usuario.id)]
