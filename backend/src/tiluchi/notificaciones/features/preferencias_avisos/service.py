"""NRF-06: qué tipos de aviso llegan por push."""

from __future__ import annotations

from tiluchi.notificaciones.domain.entidades import Preferencias, TipoAviso
from tiluchi.notificaciones.domain.puertos import RepositorioAvisosPort
from tiluchi.notificaciones.domain.reglas import TIPOS_CONFIGURABLES
from tiluchi.shared.domain.errores import ValidationError

NOMBRES_TIPOS: dict[TipoAviso, str] = {
    TipoAviso.PROCESO_COMPLETADO: "Cuando un proceso termina",
    TipoAviso.PROCESO_FALLIDO: "Cuando un proceso falla",
    TipoAviso.REVISION_PENDIENTE: "Cuando hay letra o guion para revisar",
    TipoAviso.CONSENTIMIENTO_REVOCADO: "Cambios en consentimientos faciales",
}


class ServicioPreferenciasAvisos:
    def __init__(self, avisos: RepositorioAvisosPort) -> None:
        self._avisos = avisos

    def obtener(self, usuario_id: str) -> Preferencias:
        return self._avisos.obtener_preferencias(usuario_id)

    def actualizar(
        self, usuario_id: str, push_habilitado: bool, tipos_silenciados: list[str]
    ) -> Preferencias:
        try:
            silenciados = frozenset(TipoAviso(t) for t in tipos_silenciados)
        except ValueError as exc:
            raise ValidationError("Tipo de aviso desconocido.", code="INVALID_NOTIFICATION_TYPE") from exc
        if not silenciados <= set(TIPOS_CONFIGURABLES):
            raise ValidationError(
                "Ese tipo de aviso no se puede silenciar.", code="INVALID_NOTIFICATION_TYPE"
            )
        return self._avisos.guardar_preferencias(
            Preferencias(usuario_id, push_habilitado=push_habilitado, tipos_silenciados=silenciados)
        )

    @staticmethod
    def tipos_disponibles() -> list[tuple[str, str]]:
        return [(t.value, NOMBRES_TIPOS[t]) for t in TIPOS_CONFIGURABLES]
