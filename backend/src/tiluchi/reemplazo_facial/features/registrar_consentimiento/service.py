"""Caso de uso RF-38: registrar y consultar consentimientos auditables con fecha, IP y UA."""

from __future__ import annotations

from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.reemplazo_facial.domain.entidades import (
    TEXTO_CONSENTIMIENTO_OFICIAL,
    ConsentimientoFacial,
)
from tiluchi.reemplazo_facial.domain.puertos import RepositorioConsentimientosPort
from tiluchi.shared.domain.errores import ValidationError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


class ServicioRegistrarConsentimiento:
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

    def registrar(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        aceptado: bool,
        texto_consentimiento: str | None = None,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> ConsentimientoFacial:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        if not aceptado:
            raise ValidationError(
                "Debes aceptar el consentimiento informado para usar reemplazo facial.",
                code="CONSENT_NOT_ACCEPTED",
            )
        texto = (texto_consentimiento or TEXTO_CONSENTIMIENTO_OFICIAL).strip()
        if len(texto) < 20:
            raise ValidationError(
                "El texto de consentimiento es demasiado corto.", code="INVALID_CONSENT_TEXT"
            )

        ahora = self._reloj.ahora()
        guardado = self._consentimientos.guardar(
            ConsentimientoFacial(
                id=nuevo_id(),
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                aceptado=True,
                texto_consentimiento=texto,
                ip=ip,
                user_agent=user_agent,
                activos_asociados=[],
                revocado_en=None,
                creado_en=ahora,
            )
        )
        self._bus.publicar(
            EventoDominio(
                nombre="reemplazo_facial.consentimiento_registrado",
                usuario_id=usuario_id,
                recurso_tipo="consentimiento",
                recurso_id=guardado.id,
                datos={"proyecto_id": proyecto_id, "ip": ip},
            )
        )
        return guardado

    def listar_de_proyecto(
        self, proyecto_id: str, usuario_id: str
    ) -> list[ConsentimientoFacial]:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        return self._consentimientos.listar_por_proyecto(proyecto_id)

    @staticmethod
    def texto_oficial() -> str:
        return TEXTO_CONSENTIMIENTO_OFICIAL
