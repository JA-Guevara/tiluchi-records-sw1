"""Contenedor local del módulo administracion."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.administracion.domain.puertos import (
    MonitorIALocalPort,
    RepositorioAuditoriaPort,
    RepositorioLimitesPort,
)
from tiluchi.administracion.features.consultar_auditoria.service import (
    ServicioConsultarAuditoria,
)
from tiluchi.administracion.features.estado_sistema.service import ServicioEstadoSistema
from tiluchi.administracion.features.gestionar_limites.service import (
    ServicioGestionarLimites,
)
from tiluchi.administracion.features.gestionar_usuarios.service import (
    ServicioGestionarUsuariosAdmin,
)
from tiluchi.administracion.infrastructure.monitor_ia import MonitorIALocalHttp
from tiluchi.administracion.infrastructure.repositorios import (
    RepositorioAuditoriaSql,
    RepositorioLimitesSql,
)
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort
from tiluchi.shared.infrastructure.ia_local.cliente_ollama import ClienteOllama
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)


@dataclass
class EstadoAdministracion:
    limites: RepositorioLimitesPort
    auditoria: RepositorioAuditoriaPort
    monitor_ia: MonitorIALocalPort
    reloj: RelojPort
    bus: BusEventosPort


_estado: EstadoAdministracion | None = None


def configurar(
    *,
    fabrica_sesiones: sessionmaker[Session],
    cliente_modelos: ClienteServidorModelos,
    cliente_ollama: ClienteOllama,
    reloj: RelojPort,
    bus: BusEventosPort,
    monitor_ia: MonitorIALocalPort | None = None,
) -> EstadoAdministracion:
    global _estado
    _estado = EstadoAdministracion(
        limites=RepositorioLimitesSql(fabrica_sesiones),
        auditoria=RepositorioAuditoriaSql(fabrica_sesiones),
        monitor_ia=monitor_ia
        or MonitorIALocalHttp(
            cliente_modelos=cliente_modelos, cliente_ollama=cliente_ollama
        ),
        reloj=reloj,
        bus=bus,
    )
    return _estado


def obtener_estado() -> EstadoAdministracion:
    if _estado is None:
        raise RuntimeError("El módulo administracion no ha sido configurado.")
    return _estado


def servicio_gestionar_usuarios() -> ServicioGestionarUsuariosAdmin:
    return ServicioGestionarUsuariosAdmin()


def servicio_estado_sistema() -> ServicioEstadoSistema:
    return ServicioEstadoSistema(monitor_ia=obtener_estado().monitor_ia)


def servicio_gestionar_limites() -> ServicioGestionarLimites:
    e = obtener_estado()
    return ServicioGestionarLimites(limites=e.limites, reloj=e.reloj, bus=e.bus)


def servicio_consultar_auditoria() -> ServicioConsultarAuditoria:
    return ServicioConsultarAuditoria(auditoria=obtener_estado().auditoria)
