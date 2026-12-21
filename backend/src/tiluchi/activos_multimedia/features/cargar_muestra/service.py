"""Caso de uso AYU-03: cargar una pista musical de muestra en 1 clic para probar el estudio."""

from __future__ import annotations

from tiluchi.activos_multimedia.domain.entidades import ActivoMultimedia
from tiluchi.activos_multimedia.domain.puertos import RepositorioActivosPort
from tiluchi.activos_multimedia.domain.reglas import generar_wav_muestra_musical
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)
from tiluchi.shared.domain.puertos import AlmacenamientoPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


class ServicioCargarMuestra:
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

    def ejecutar(self, *, proyecto_id: str, usuario_id: str) -> ActivoMultimedia:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        duracion = 12.0
        contenido = generar_wav_muestra_musical(duracion_segundos=duracion)
        activo_id = nuevo_id()
        nombre = "muestra_tiluchi_demo.wav"
        clave = f"proyectos/{proyecto_id}/subidos/{activo_id}_{nombre}"
        tamano = self._almacenamiento.guardar_bytes(clave, contenido, "audio/wav")
        ahora = self._reloj.ahora()

        return self._activos.guardar(
            ActivoMultimedia(
                id=activo_id,
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipo=MediaAssetKind.ORIGINAL_AUDIO,
                origen=MediaAssetOrigin.UPLOADED,
                estado=MediaAssetStatus.READY,
                nombre_archivo=nombre,
                tipo_mime="audio/wav",
                clave_objeto=clave,
                tamano_bytes=tamano,
                duracion_segundos=duracion,
                metadatos={"muestra_demo": True, "bpm_estimado": 120},
                creado_en=ahora,
                actualizado_en=ahora,
            )
        )
