"""Caso de uso: importar audio o vídeo directamente desde un enlace público (con protección SSRF)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from tiluchi.activos_multimedia.domain.entidades import (
    ActivoMultimedia,
    LimitesActivoUsuario,
)
from tiluchi.activos_multimedia.domain.puertos import (
    DescargadorExternoPort,
    LimitesUsuarioActivosPort,
    MedidorDuracionPort,
    RepositorioActivosPort,
)
from tiluchi.activos_multimedia.domain.reglas import (
    TIPOS_AUDIO,
    TIPOS_VIDEO,
    sanitizar_nombre_archivo,
    validar_mime_para_tipo,
    validar_tamano_y_duracion,
    validar_url_externa,
)
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)
from tiluchi.shared.domain.errores import ValidationError
from tiluchi.shared.domain.puertos import AlmacenamientoPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


class ServicioImportarDesdeEnlace:
    def __init__(
        self,
        *,
        activos: RepositorioActivosPort,
        almacenamiento: AlmacenamientoPort,
        descargador: DescargadorExternoPort,
        medidor: MedidorDuracionPort,
        reloj: RelojPort,
        limites: LimitesUsuarioActivosPort | None = None,
    ) -> None:
        self._activos = activos
        self._almacenamiento = almacenamiento
        self._descargador = descargador
        self._medidor = medidor
        self._reloj = reloj
        self._limites = limites

    def _obtener_limites(self, usuario_id: str) -> LimitesActivoUsuario:
        if self._limites is None:
            return LimitesActivoUsuario()
        return self._limites.obtener_limites(usuario_id)

    @staticmethod
    def _resolver_tipo(tipo_solicitado: str | None, modo: Literal["audio", "video"], mime: str) -> MediaAssetKind:
        if tipo_solicitado:
            try:
                return MediaAssetKind(tipo_solicitado)
            except ValueError as exc:
                raise ValidationError(
                    f"Tipo de activo multimedia no soportado: '{tipo_solicitado}'.",
                    code="INVALID_ASSET_KIND",
                ) from exc
        if mime.startswith("image/"):
            return MediaAssetKind.FACE_SWAP_SOURCE_IMAGE
        if mime.startswith("video/") or modo == "video":
            return MediaAssetKind.ORIGINAL_VIDEO
        return MediaAssetKind.ORIGINAL_AUDIO

    def ejecutar(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        url: str,
        modo: Literal["audio", "video"] = "audio",
        tipo: str | None = None,
        nombre_opcional: str | None = None,
    ) -> ActivoMultimedia:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        url_limpia = validar_url_externa(url)
        limites = self._obtener_limites(usuario_id)

        descarga = self._descargador.descargar(
            url_limpia,
            modo=modo,
            max_bytes=limites.max_tamano_bytes,
        )
        tipo_enum = self._resolver_tipo(tipo, modo, descarga.tipo_mime)
        mime_valido = validar_mime_para_tipo(tipo_enum, descarga.tipo_mime)

        ext_original = Path(descarga.nombre_archivo).suffix or (
            ".mp3" if mime_valido.startswith("audio/") else ".mp4"
        )
        nombre_base = nombre_opcional.strip() if nombre_opcional and nombre_opcional.strip() else descarga.nombre_archivo
        if "." not in nombre_base:
            nombre_base = f"{nombre_base}{ext_original}"
        nombre_limpio = sanitizar_nombre_archivo(nombre_base)

        duracion: float | None = None
        if tipo_enum in TIPOS_AUDIO or tipo_enum in TIPOS_VIDEO:
            try:
                duracion = self._medidor.medir(descarga.contenido, mime_valido)
            except ValidationError:
                duracion = None

        validar_tamano_y_duracion(
            tamano_bytes=len(descarga.contenido),
            duracion_segundos=duracion,
            max_tamano_bytes=limites.max_tamano_bytes,
            max_duracion_segundos=limites.max_duracion_segundos,
        )

        activo_id = nuevo_id()
        clave = f"proyectos/{proyecto_id}/subidos/{activo_id}_{nombre_limpio}"
        tamano = self._almacenamiento.guardar_bytes(clave, descarga.contenido, mime_valido)
        ahora = self._reloj.ahora()

        return self._activos.guardar(
            ActivoMultimedia(
                id=activo_id,
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipo=tipo_enum,
                origen=MediaAssetOrigin.UPLOADED,
                estado=MediaAssetStatus.READY,
                nombre_archivo=nombre_limpio,
                tipo_mime=mime_valido,
                clave_objeto=clave,
                tamano_bytes=tamano,
                duracion_segundos=duracion,
                metadatos={
                    "origen_url": url_limpia,
                    "plataforma": descarga.plataforma or "enlace",
                    "titulo_origen": descarga.titulo or "",
                    "modo_importacion": modo,
                },
                creado_en=ahora,
                actualizado_en=ahora,
            )
        )
