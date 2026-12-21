"""Casos de uso RF-16 + RF-20: solicitud de URL firmada y confirmación verificada."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.activos_multimedia.domain.entidades import (
    ActivoMultimedia,
    LimitesActivoUsuario,
)
from tiluchi.activos_multimedia.domain.puertos import (
    LimitesUsuarioActivosPort,
    MedidorDuracionPort,
    RepositorioActivosPort,
)
from tiluchi.activos_multimedia.domain.reglas import (
    sanitizar_nombre_archivo,
    validar_mime_para_tipo,
    validar_tamano_y_duracion,
)
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError, ValidationError
from tiluchi.shared.domain.puertos import AlmacenamientoPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


@dataclass(frozen=True)
class ResultadoSolicitudSubida:
    activo: ActivoMultimedia
    url_subida: str
    tamano_max_bytes: int
    expira_segundos: int


class ServicioSubirActivo:
    def __init__(
        self,
        *,
        activos: RepositorioActivosPort,
        almacenamiento: AlmacenamientoPort,
        reloj: RelojPort,
        medidor: MedidorDuracionPort,
        limites: LimitesUsuarioActivosPort | None = None,
    ) -> None:
        self._activos = activos
        self._almacenamiento = almacenamiento
        self._reloj = reloj
        self._limites = limites
        self._medidor = medidor

    def _obtener_limites(self, usuario_id: str) -> LimitesActivoUsuario:
        if self._limites is None:
            return LimitesActivoUsuario()
        return self._limites.obtener_limites(usuario_id)

    @staticmethod
    def _parsear_tipo(tipo: str) -> MediaAssetKind:
        try:
            return MediaAssetKind(tipo)
        except ValueError as exc:
            raise ValidationError(
                f"Tipo de activo multimedia no soportado: '{tipo}'.",
                code="INVALID_ASSET_KIND",
            ) from exc

    def solicitar(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        tipo: str,
        nombre_archivo: str,
        tipo_mime: str,
        tamano_estimado_bytes: int | None = None,
        duracion_segundos: float | None = None,
    ) -> ResultadoSolicitudSubida:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        tipo_enum = self._parsear_tipo(tipo)
        mime = validar_mime_para_tipo(tipo_enum, tipo_mime)
        nombre_limpio = sanitizar_nombre_archivo(nombre_archivo)
        limites = self._obtener_limites(usuario_id)

        if tamano_estimado_bytes is not None and tamano_estimado_bytes > limites.max_tamano_bytes:
            raise ValidationError(
                f"El archivo supera el límite máximo permitido ({limites.max_tamano_mb} MB).",
                code="FILE_TOO_LARGE",
            )
        if duracion_segundos is not None and duracion_segundos > limites.max_duracion_segundos:
            raise ValidationError(
                f"La duración supera el límite permitido ({limites.max_duracion_segundos:.0f}s).",
                code="DURATION_EXCEEDED",
            )

        activo_id = nuevo_id()
        clave = f"proyectos/{proyecto_id}/subidos/{activo_id}_{nombre_limpio}"
        expira = 900
        url = self._almacenamiento.url_subida_firmada(
            clave,
            mime,
            tamano_max_bytes=limites.max_tamano_bytes,
            expira_segundos=expira,
        )
        ahora = self._reloj.ahora()
        activo = self._activos.guardar(
            ActivoMultimedia(
                id=activo_id,
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipo=tipo_enum,
                origen=MediaAssetOrigin.UPLOADED,
                estado=MediaAssetStatus.UPLOADING,
                nombre_archivo=nombre_limpio,
                tipo_mime=mime,
                clave_objeto=clave,
                tamano_bytes=tamano_estimado_bytes,
                duracion_segundos=duracion_segundos,
                metadatos={},
                creado_en=ahora,
                actualizado_en=ahora,
            )
        )
        return ResultadoSolicitudSubida(
            activo=activo,
            url_subida=url,
            tamano_max_bytes=limites.max_tamano_bytes,
            expira_segundos=expira,
        )

    def confirmar(
        self,
        *,
        activo_id: str,
        usuario_id: str,
        duracion_segundos: float | None = None,
        metadatos: dict[str, Any] | None = None,
    ) -> ActivoMultimedia:
        activo = self._activos.buscar_por_id(activo_id)
        if activo is None:
            raise NotFoundError("Activo multimedia no encontrado.", code="ASSET_NOT_FOUND")
        if activo.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre este activo.", code="ASSET_FORBIDDEN")

        meta_obj = self._almacenamiento.inspeccionar_objeto(activo.clave_objeto)
        if not meta_obj.existe:
            activo.estado = MediaAssetStatus.FAILED
            activo.actualizado_en = self._reloj.ahora()
            self._activos.guardar(activo)
            raise ValidationError(
                "El archivo no existe en el almacenamiento; vuelve a subirlo.",
                code="OBJECT_NOT_UPLOADED",
            )

        limites = self._obtener_limites(usuario_id)
        mime_real = meta_obj.tipo_mime or activo.tipo_mime
        if mime_real and mime_real != "application/octet-stream":
            validar_mime_para_tipo(activo.tipo, mime_real)
            activo.tipo_mime = mime_real.split(";")[0].strip().lower()

        duracion_final = None
        try:
            # Validar el tamano antes de leer el objeto por completo.
            validar_tamano_y_duracion(
                tamano_bytes=meta_obj.tamano_bytes, duracion_segundos=None,
                max_tamano_bytes=limites.max_tamano_bytes,
                max_duracion_segundos=limites.max_duracion_segundos,
            )
            if activo.tipo_mime.startswith(("audio/", "video/")):
                ruta_fn = getattr(self._almacenamiento, "ruta_fisica", None)
                medir_ruta_fn = getattr(self._medidor, "medir_ruta", None)
                if callable(ruta_fn) and callable(medir_ruta_fn):
                    duracion_final = medir_ruta_fn(
                        ruta_fn(activo.clave_objeto), activo.tipo_mime
                    )
                else:
                    duracion_final = self._medidor.medir(
                        self._almacenamiento.leer_bytes(activo.clave_objeto), activo.tipo_mime
                    )
            validar_tamano_y_duracion(
                tamano_bytes=meta_obj.tamano_bytes,
                duracion_segundos=duracion_final,
                max_tamano_bytes=limites.max_tamano_bytes,
                max_duracion_segundos=limites.max_duracion_segundos,
            )
        except ValidationError:
            self._almacenamiento.eliminar_objeto(activo.clave_objeto)
            activo.estado = MediaAssetStatus.FAILED
            activo.actualizado_en = self._reloj.ahora()
            self._activos.guardar(activo)
            raise

        activo.tamano_bytes = meta_obj.tamano_bytes
        activo.duracion_segundos = duracion_final
        if metadatos:
            activo.metadatos = {**activo.metadatos, **metadatos}
        activo.estado = MediaAssetStatus.READY
        activo.actualizado_en = self._reloj.ahora()
        guardado = self._activos.guardar(activo)

        if guardado.tipo == MediaAssetKind.PROJECT_COVER_IMAGE:
            proyectos_api.actualizar_portada(guardado.proyecto_id, usuario_id, guardado.id)

        return guardado
