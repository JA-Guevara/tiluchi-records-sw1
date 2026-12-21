"""Adaptador de almacenamiento local en disco (desarrollo/pruebas sin S3/MinIO)."""

from __future__ import annotations

import hashlib
import hmac
import mimetypes
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode

from tiluchi.shared.domain.errores import NotFoundError, UnauthorizedError, ValidationError
from tiluchi.shared.domain.tipos import MetadatosObjeto


class AlmacenamientoLocal:
    """Implementa AlmacenamientoPort guardando archivos en disco con firmas HMAC."""

    def __init__(self, directorio_raiz: str, url_base_publica: str, secreto_firma: str) -> None:
        self._raiz = Path(directorio_raiz).resolve()
        self._raiz.mkdir(parents=True, exist_ok=True)
        self._url_base = url_base_publica.rstrip("/")
        self._secreto = secreto_firma.encode("utf-8")

    def _ruta_segura(self, clave_objeto: str) -> Path:
        limpia = clave_objeto.lstrip("/").replace("\\", "/")
        destino = (self._raiz / limpia).resolve()
        if self._raiz != destino and self._raiz not in destino.parents:
            raise ValidationError("Clave de almacenamiento fuera de directorio permitido.")
        return destino

    def _firmar(self, accion: str, clave_objeto: str, expira: int) -> str:
        mensaje = f"{accion}:{clave_objeto}:{expira}".encode("utf-8")
        return hmac.new(self._secreto, mensaje, hashlib.sha256).hexdigest()

    def verificar_firma(self, accion: str, clave_objeto: str, expira: int, firma: str) -> None:
        if time.time() > expira:
            raise UnauthorizedError("La URL firmada ha expirado.", code="SIGNED_URL_EXPIRED")
        esperada = self._firmar(accion, clave_objeto, expira)
        if not hmac.compare_digest(esperada, firma):
            raise UnauthorizedError("Firma de URL inválida.", code="INVALID_SIGNATURE")

    def url_subida_firmada(
        self,
        clave_objeto: str,
        tipo_mime: str,
        tamano_max_bytes: int | None = None,
        expira_segundos: int = 900,
    ) -> str:
        expira = int(time.time()) + expira_segundos
        params: dict[str, str | int] = {
            "clave": clave_objeto,
            "mime": tipo_mime,
            "expira": expira,
            "firma": self._firmar("upload", clave_objeto, expira),
        }
        if tamano_max_bytes is not None:
            params["max_bytes"] = tamano_max_bytes
        return f"{self._url_base}/almacenamiento/subir?{urlencode(params)}"

    def url_descarga_firmada(
        self,
        clave_objeto: str,
        nombre_archivo: str,
        disposicion: str = "attachment",
        expira_segundos: int = 3600,
    ) -> str:
        expira = int(time.time()) + expira_segundos
        params = {
            "clave": clave_objeto,
            "nombre": nombre_archivo,
            "disposicion": disposicion,
            "expira": expira,
            "firma": self._firmar("download", clave_objeto, expira),
        }
        return f"{self._url_base}/almacenamiento/descargar?{urlencode(params)}"

    def inspeccionar_objeto(self, clave_objeto: str) -> MetadatosObjeto:
        ruta = self._ruta_segura(clave_objeto)
        if not ruta.is_file():
            return MetadatosObjeto(existe=False)
        mime, _ = mimetypes.guess_type(ruta.name)
        return MetadatosObjeto(
            existe=True,
            tamano_bytes=ruta.stat().st_size,
            tipo_mime=mime or "application/octet-stream",
        )

    def preparar_escritura_temporal(self, clave_objeto: str) -> tuple[Path, Path]:
        """Devuelve (ruta_temporal, ruta_final) dentro del almacenamiento para streaming sin RAM."""
        destino = self._ruta_segura(clave_objeto)
        destino.parent.mkdir(parents=True, exist_ok=True)
        temporal = destino.parent / f".{destino.name}.{uuid.uuid4().hex}.part"
        return temporal, destino

    def guardar_bytes(self, clave_objeto: str, contenido: bytes, tipo_mime: str) -> int:
        ruta = self._ruta_segura(clave_objeto)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(contenido)
        return len(contenido)

    def leer_bytes(self, clave_objeto: str) -> bytes:
        ruta = self._ruta_segura(clave_objeto)
        if not ruta.is_file():
            raise NotFoundError(f"Archivo no encontrado en almacenamiento: {clave_objeto}")
        return ruta.read_bytes()

    def ruta_fisica(self, clave_objeto: str) -> Path:
        ruta = self._ruta_segura(clave_objeto)
        if not ruta.is_file():
            raise NotFoundError(f"Archivo no encontrado en almacenamiento: {clave_objeto}")
        return ruta

    def eliminar_objeto(self, clave_objeto: str) -> None:
        ruta = self._ruta_segura(clave_objeto)
        if ruta.is_file():
            ruta.unlink(missing_ok=True)

    def eliminar_varios(self, claves_objeto: list[str]) -> None:
        for clave in claves_objeto:
            self.eliminar_objeto(clave)
