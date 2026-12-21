"""Caso de uso RF-43: revocar consentimiento y purgar fotos, miniaturas y resultados faciales."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.reemplazo_facial.domain.puertos import RepositorioConsentimientosPort
from tiluchi.shared.domain.enums import MediaAssetKind
from tiluchi.shared.domain.errores import ConflictError, ForbiddenError, NotFoundError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort

_TIPOS_FACIALES_SENSIBLES = {
    MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
    MediaAssetKind.FACE_SWAP_PREVIEW_IMAGE,
    MediaAssetKind.FACE_SWAP_RESULT_VIDEO,
}


@dataclass(frozen=True)
class ResultadoRevocacion:
    consentimiento_id: str
    activos_eliminados: int


class ServicioRevocarConsentimiento:
    def __init__(
        self,
        *,
        consentimientos: RepositorioConsentimientosPort,
        reloj: RelojPort,
        bus: BusEventosPort,
    ) -> None:
        self._consentimientos = consentimientos
        self._reloj = reloj
        self._bus = bus

    def ejecutar(
        self,
        *,
        proyecto_id: str,
        consentimiento_id: str,
        usuario_id: str,
    ) -> ResultadoRevocacion:
        consentimiento = self._consentimientos.buscar_por_id(consentimiento_id)
        if consentimiento is None or consentimiento.proyecto_id != proyecto_id:
            raise NotFoundError("Consentimiento no encontrado.", code="CONSENT_NOT_FOUND")
        if consentimiento.usuario_id != usuario_id:
            raise ForbiddenError(
                "No tienes permiso para revocar este consentimiento.", code="CONSENT_FORBIDDEN"
            )
        if consentimiento.revocado_en is not None:
            raise ConflictError("El consentimiento ya fue revocado.", code="CONSENT_ALREADY_REVOKED")

        ahora = self._reloj.ahora()
        self._consentimientos.marcar_revocado(consentimiento.id, ahora)

        # Purgar activos asociados directamente + activos faciales del proyecto
        ids_a_eliminar = set(consentimiento.activos_asociados)
        for activo in activos_api.listar_activos_proyecto(proyecto_id):
            if activo.tipo in _TIPOS_FACIALES_SENSIBLES:
                ids_a_eliminar.add(activo.id)

        eliminados = activos_api.eliminar_activos_por_ids(list(ids_a_eliminar))
        self._bus.publicar(
            EventoDominio(
                nombre="reemplazo_facial.consentimiento_revocado",
                usuario_id=usuario_id,
                recurso_tipo="consentimiento",
                recurso_id=consentimiento.id,
                datos={
                    "proyecto_id": proyecto_id,
                    "activos_eliminados": eliminados,
                },
            )
        )
        return ResultadoRevocacion(
            consentimiento_id=consentimiento.id,
            activos_eliminados=eliminados,
        )
