"""Contenedor local del módulo reemplazo_facial."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.reemplazo_facial.domain.puertos import (
    DetectorRostrosPort,
    ProcesadorVideoFacialPort,
    ReemplazadorRostrosPort,
    RepositorioConsentimientosPort,
)
from tiluchi.reemplazo_facial.features.analizar_rostros.service import (
    FlujoAnalisisRostros,
    ServicioAnalizarRostros,
)
from tiluchi.reemplazo_facial.features.planificar_reemplazo.service import (
    FlujoReemplazoFacial,
    ServicioPlanificarReemplazo,
)
from tiluchi.reemplazo_facial.features.registrar_consentimiento.service import (
    ServicioRegistrarConsentimiento,
)
from tiluchi.reemplazo_facial.features.revocar_consentimiento.service import (
    ServicioRevocarConsentimiento,
)
from tiluchi.reemplazo_facial.features.vista_previa.service import (
    FlujoVistaPreviaFacial,
    ServicioVistaPreviaFacial,
)
from tiluchi.reemplazo_facial.infrastructure.adaptador_ia import (
    DetectorRostrosServidorModelos,
    ReemplazadorRostrosServidorModelos,
)
from tiluchi.reemplazo_facial.infrastructure.marcador_ffmpeg import (
    ProcesadorVideoFacialFfmpeg,
)
from tiluchi.reemplazo_facial.infrastructure.repositorios import RepositorioConsentimientosSql
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)


@dataclass
class EstadoReemplazoFacial:
    consentimientos: RepositorioConsentimientosPort
    detector: DetectorRostrosPort
    reemplazador: ReemplazadorRostrosPort
    procesador_video: ProcesadorVideoFacialPort
    reloj: RelojPort
    bus: BusEventosPort


_estado: EstadoReemplazoFacial | None = None


def configurar(
    *,
    ffmpeg_path: str | None = None,
    fabrica_sesiones: sessionmaker[Session],
    cliente_ia: ClienteServidorModelos,
    reloj: RelojPort,
    bus: BusEventosPort,
    detector: DetectorRostrosPort | None = None,
    reemplazador: ReemplazadorRostrosPort | None = None,
    procesador_video: ProcesadorVideoFacialPort | None = None,
) -> EstadoReemplazoFacial:
    global _estado
    _estado = EstadoReemplazoFacial(
        consentimientos=RepositorioConsentimientosSql(fabrica_sesiones),
        detector=detector or DetectorRostrosServidorModelos(cliente_ia),
        reemplazador=reemplazador or ReemplazadorRostrosServidorModelos(cliente_ia),
        procesador_video=procesador_video or ProcesadorVideoFacialFfmpeg(ffmpeg_path),
        reloj=reloj,
        bus=bus,
    )
    return _estado


def obtener_estado() -> EstadoReemplazoFacial:
    if _estado is None:
        raise RuntimeError("El módulo reemplazo_facial no ha sido configurado.")
    return _estado


def construir_flujos() -> list[object]:
    e = obtener_estado()
    return [
        FlujoAnalisisRostros(e.detector),
        FlujoVistaPreviaFacial(
            reemplazador=e.reemplazador,
            procesador_video=e.procesador_video,
            consentimientos=e.consentimientos,
        ),
        FlujoReemplazoFacial(
            reemplazador=e.reemplazador,
            procesador_video=e.procesador_video,
            consentimientos=e.consentimientos,
            bus=e.bus,
        ),
    ]


def servicio_registrar_consentimiento() -> ServicioRegistrarConsentimiento:
    e = obtener_estado()
    return ServicioRegistrarConsentimiento(
        consentimientos=e.consentimientos, reloj=e.reloj, bus=e.bus
    )


def servicio_revocar_consentimiento() -> ServicioRevocarConsentimiento:
    e = obtener_estado()
    return ServicioRevocarConsentimiento(
        consentimientos=e.consentimientos, reloj=e.reloj, bus=e.bus
    )


def servicio_analizar_rostros() -> ServicioAnalizarRostros:
    return ServicioAnalizarRostros()


def servicio_vista_previa() -> ServicioVistaPreviaFacial:
    return ServicioVistaPreviaFacial()


def servicio_planificar_reemplazo() -> ServicioPlanificarReemplazo:
    return ServicioPlanificarReemplazo()
