"""Caso de uso RF-23: limpieza automática y manual de subidas no confirmadas."""

from __future__ import annotations

from datetime import timedelta

from tiluchi.activos_multimedia.domain.puertos import RepositorioActivosPort
from tiluchi.shared.domain.puertos import AlmacenamientoPort, RelojPort


class ServicioLimpiarTemporales:
    def __init__(
        self,
        *,
        activos: RepositorioActivosPort,
        almacenamiento: AlmacenamientoPort,
        reloj: RelojPort,
    ) -> None:
        self._activos = activos
        self._almacenamiento = almacenamiento
        self._reloj = reloj

    def limpiar_huerfanos(self, *, antiguedad_minutos: int = 60) -> int:
        limite = self._reloj.ahora() - timedelta(minutes=antiguedad_minutos)
        huerfanos = self._activos.listar_huerfanos_antes_de(limite)
        eliminados = 0
        for activo in huerfanos:
            referencias = self._activos.contar_referencias_clave(activo.clave_objeto)
            self._activos.eliminar(activo.id)
            if referencias <= 1:
                self._almacenamiento.eliminar_objeto(activo.clave_objeto)
            eliminados += 1
        return eliminados
