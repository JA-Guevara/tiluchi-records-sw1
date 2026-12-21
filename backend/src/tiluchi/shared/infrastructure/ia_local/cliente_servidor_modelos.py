"""Cliente HTTP genérico para el servidor local de modelos (ia-local :8100).

Sin lógica de negocio: únicamente habla el contrato HTTP de ia-local y traduce
errores de red/estado a errores del dominio.
"""

from __future__ import annotations

from typing import Any

import httpx

from tiluchi.shared.domain.errores import (
    ExternalGatewayError,
    ServiceUnavailableError,
    ValidationError,
)


class ClienteServidorModelos:
    def __init__(self, base_url: str, timeout_corto: float = 5.0, timeout_largo: float = 1800.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_corto = timeout_corto
        self._timeout_largo = timeout_largo

    def _manejar_respuesta(self, respuesta: httpx.Response) -> dict[str, Any]:
        if respuesta.status_code == 503:
            detalle = self._extraer_detalle(respuesta)
            raise ServiceUnavailableError(detalle, code="AI_MODEL_UNAVAILABLE")
        if respuesta.status_code == 422:
            try:
                detalle = respuesta.json().get("detail", {})
            except (ValueError, AttributeError):
                detalle = {}
            if isinstance(detalle, dict) and detalle.get("codigo") == "contenido_rechazado":
                raise ValidationError("Contenido rechazado por el modelo.", code="AI_CONTENT_REJECTED")
        if respuesta.status_code in {400, 422}:
            detalle = self._extraer_detalle(respuesta)
            raise ValidationError(detalle, code="AI_INVALID_INPUT")
        if respuesta.status_code >= 400:
            detalle = self._extraer_detalle(respuesta)
            raise ExternalGatewayError(detalle, code="AI_MODEL_ERROR")
        return respuesta.json()

    @staticmethod
    def _extraer_detalle(respuesta: httpx.Response) -> str:
        try:
            cuerpo = respuesta.json()
            return str(cuerpo.get("detail") or cuerpo)
        except Exception:
            return respuesta.text[:500] or f"HTTP {respuesta.status_code}"

    def _request_json(self, metodo: str, ruta: str, timeout: float, **kwargs: Any) -> dict[str, Any]:
        url = f"{self._base_url}{ruta}"
        try:
            with httpx.Client(timeout=timeout) as cliente:
                resp = cliente.request(metodo, url, **kwargs)
            return self._manejar_respuesta(resp)
        except (ServiceUnavailableError, ValidationError, ExternalGatewayError):
            raise
        except httpx.TimeoutException as exc:
            raise ExternalGatewayError(
                f"El servidor de modelos tardó demasiado en {ruta}.", code="AI_TIMEOUT"
            ) from exc
        except (httpx.HTTPError, ImportError, ValueError) as exc:
            raise ServiceUnavailableError(
                f"No se pudo conectar con el servidor de modelos ({self._base_url}).",
                code="AI_UNREACHABLE",
            ) from exc

    def salud(self) -> dict[str, Any]:
        return self._request_json("GET", "/salud", timeout=self._timeout_corto)

    def modelos(self) -> dict[str, Any]:
        return self._request_json("GET", "/modelos", timeout=self._timeout_corto)

    def separar_audio(self, nombre_archivo: str, contenido: bytes, modelo: str = "roformer") -> dict[str, Any]:
        return self._request_json(
            "POST",
            "/audio/separar",
            timeout=self._timeout_largo,
            files={"archivo": (nombre_archivo, contenido)},
            data={"modelo": modelo},
        )

    def transcribir_audio(
        self,
        nombre_archivo: str,
        contenido: bytes,
        *,
        idioma: str | None = None,
        traducir: bool = False,
    ) -> dict[str, Any]:
        datos: dict[str, str] = {"traducir": "true" if traducir else "false"}
        if idioma:
            datos["idioma"] = idioma
        return self._request_json(
            "POST",
            "/audio/transcribir",
            timeout=self._timeout_largo,
            files={"archivo": (nombre_archivo, contenido)},
            data=datos,
        )

    def detectar_rostros(
        self,
        nombre_video: str,
        contenido_video: bytes,
        *,
        intervalo_segundos: float = 2.0,
        max_rostros: int = 12,
    ) -> dict[str, Any]:
        return self._request_json(
            "POST",
            "/rostros/detectar",
            timeout=self._timeout_largo,
            files={"video": (nombre_video, contenido_video)},
            data={
                "intervalo_segundos": str(intervalo_segundos),
                "max_rostros": str(max_rostros),
            },
        )

    def reemplazar_rostro(
        self,
        nombre_video: str,
        contenido_video: bytes,
        nombre_foto: str,
        contenido_foto: bytes,
        *,
        frame_referencia: int = 0,
        posicion_rostro: int = 0,
        modelo: str = "hyperswap_1a_256",
        modo_selector: str = "reference",
        distancia_rostro: float = 0.6,
    ) -> dict[str, Any]:
        return self._request_json(
            "POST",
            "/rostros/reemplazar",
            timeout=self._timeout_largo,
            files={
                "video": (nombre_video, contenido_video),
                "foto": (nombre_foto, contenido_foto),
            },
            data={
                "frame_referencia": str(frame_referencia),
                "posicion_rostro": str(posicion_rostro),
                "modelo": modelo,
                "modo_selector": modo_selector,
                "distancia_rostro": f"{distancia_rostro:.2f}",
            },
        )

    def generar_imagen(
        self,
        *,
        prompt: str,
        negative_prompt: str | None = None,
        ancho: int = 768,
        alto: int = 432,
        pasos: int = 25,
        guia: float = 7.5,
        semilla: int | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "prompt": prompt,
            "ancho": ancho,
            "alto": alto,
            "pasos": pasos,
            "guia": guia,
        }
        if negative_prompt:
            payload["negative_prompt"] = negative_prompt
        if semilla is not None:
            payload["semilla"] = semilla
        return self._request_json(
            "POST", "/imagenes/generar", timeout=self._timeout_largo, json=payload
        )

    def animar_video(
        self,
        nombre_imagen: str,
        contenido_imagen: bytes,
        *,
        cuadros: int = 24,
        motion_bucket_id: int = 127,
        fps: int = 12,
        pasos: int = 12,
        ancho: int = 768,
        alto: int = 432,
        semilla: int | None = None,
        prompt: str | None = None,
        intensidad: float | None = None,
    ) -> dict[str, Any]:
        datos: dict[str, str] = {
            "cuadros": str(cuadros),
            "motion_bucket_id": str(motion_bucket_id),
            "fps": str(fps),
            "pasos": str(pasos),
            "ancho": str(ancho),
            "alto": str(alto),
        }
        if semilla is not None:
            datos["semilla"] = str(semilla)
        if prompt and prompt.strip():
            datos["prompt"] = prompt.strip()
        if intensidad is not None:
            datos["intensidad"] = f"{intensidad:.2f}"
        return self._request_json(
            "POST",
            "/video/animar",
            timeout=self._timeout_largo,
            files={"imagen": (nombre_imagen, contenido_imagen)},
            data=datos,
        )

    def descargar_resultado(self, ruta_relativa: str) -> bytes:
        url = (
            ruta_relativa
            if ruta_relativa.startswith(("http://", "https://"))
            else f"{self._base_url}{ruta_relativa}"
        )
        try:
            with httpx.Client(timeout=self._timeout_largo) as cliente:
                resp = cliente.get(url)
                resp.raise_for_status()
                return resp.content
        except (httpx.HTTPError, ImportError, ValueError) as exc:
            raise ExternalGatewayError(
                f"No se pudo descargar el resultado de IA ({ruta_relativa}).",
                code="AI_DOWNLOAD_ERROR",
            ) from exc

    def borrar_resultado(self, identificador_o_ruta: str) -> None:
        identificador = identificador_o_ruta
        if identificador.startswith("/resultados/"):
            partes = identificador.strip("/").split("/")
            if len(partes) >= 2:
                identificador = partes[1]
        try:
            with httpx.Client(timeout=self._timeout_corto) as cliente:
                cliente.delete(f"{self._base_url}/resultados/{identificador}")
        except (httpx.HTTPError, ImportError, ValueError):
            pass
