"""Contenedor local del módulo asistente_creativo."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.asistente_creativo.domain.puertos import (
    ControlFrecuenciaPort,
    ProveedorLLMPort,
    RepositorioConversacionesPort,
)
from tiluchi.asistente_creativo.features.conversar_asistente.service import (
    ServicioConversarAsistente,
)
from tiluchi.asistente_creativo.features.gestionar_conversaciones.service import (
    ServicioGestionarConversaciones,
)
from tiluchi.asistente_creativo.features.sugerir_contenido.service import (
    ServicioSugerirContenido,
)
from tiluchi.asistente_creativo.infrastructure.limitador import (
    ControlFrecuenciaAsistente,
)
from tiluchi.asistente_creativo.infrastructure.proveedor_respaldo import (
    ProveedorLLMConRespaldo,
)
from tiluchi.asistente_creativo.infrastructure.repositorios import (
    RepositorioConversacionesSql,
)
from tiluchi.shared.domain.puertos import RelojPort
from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM


@dataclass
class EstadoAsistenteCreativo:
    conversaciones: RepositorioConversacionesPort
    llm: ProveedorLLMPort
    reloj: RelojPort
    frecuencia: ControlFrecuenciaPort


_estado: EstadoAsistenteCreativo | None = None


def configurar(
    *,
    fabrica_sesiones: sessionmaker[Session],
    cadena_llm: CadenaLLM,
    reloj: RelojPort,
    llm: ProveedorLLMPort | None = None,
    frecuencia: ControlFrecuenciaPort | None = None,
) -> EstadoAsistenteCreativo:
    global _estado
    _estado = EstadoAsistenteCreativo(
        conversaciones=RepositorioConversacionesSql(fabrica_sesiones),
        llm=llm or ProveedorLLMConRespaldo(cadena=cadena_llm),
        reloj=reloj,
        frecuencia=frecuencia or ControlFrecuenciaAsistente(reloj),
    )
    return _estado


def obtener_estado() -> EstadoAsistenteCreativo:
    if _estado is None:
        raise RuntimeError("El módulo asistente_creativo no ha sido configurado.")
    return _estado


def servicio_conversar_asistente() -> ServicioConversarAsistente:
    e = obtener_estado()
    return ServicioConversarAsistente(
        conversaciones=e.conversaciones,
        llm=e.llm,
        reloj=e.reloj,
        frecuencia=e.frecuencia,
    )


def servicio_gestionar_conversaciones() -> ServicioGestionarConversaciones:
    return ServicioGestionarConversaciones(conversaciones=obtener_estado().conversaciones)


def servicio_sugerir_contenido() -> ServicioSugerirContenido:
    return ServicioSugerirContenido(llm=obtener_estado().llm)
