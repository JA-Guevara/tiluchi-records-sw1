"""Adaptadores HTTP hacia ia-local para detección/reemplazo facial con filtro NSFW (RF-45, RNF-06)."""

from __future__ import annotations

from tiluchi.reemplazo_facial.domain.entidades import RostroDetectado
from tiluchi.shared.domain.errores import ExternalGatewayError, ValidationError
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)


class DetectorRostrosServidorModelos:
    def __init__(self, cliente: ClienteServidorModelos) -> None:
        self._cliente = cliente

    def detectar(
        self,
        nombre_video: str,
        video_bytes: bytes,
        *,
        intervalo_segundos: float = 2.0,
        max_rostros: int = 12,
    ) -> list[RostroDetectado]:
        resp = self._cliente.detectar_rostros(
            nombre_video,
            video_bytes,
            intervalo_segundos=intervalo_segundos,
            max_rostros=max_rostros,
        )
        rostros: list[RostroDetectado] = []
        primera_ruta: str | None = None
        try:
            for item in resp.get("rostros") or []:
                if not isinstance(item, dict):
                    continue
                ruta_mini = str(item.get("miniatura_url") or "")
                mini_bytes: bytes | None = None
                if ruta_mini:
                    if primera_ruta is None:
                        primera_ruta = ruta_mini
                    try:
                        mini_bytes = self._cliente.descargar_resultado(ruta_mini)
                    except ExternalGatewayError:
                        mini_bytes = None
                rostros.append(
                    RostroDetectado(
                        indice=len(rostros),
                        frame_referencia=int(item.get("frame_referencia", 0)),
                        posicion_rostro=int(item.get("posicion_rostro", 0)),
                        segundo=float(item.get("segundo", 0.0)),
                        apariciones=int(item.get("apariciones", 1)),
                        confianza=float(item.get("confianza", 0.9)),
                        bbox=[float(v) for v in (item.get("bbox") or [])],
                        miniatura_bytes=mini_bytes,
                    )
                )
        finally:
            if primera_ruta:
                self._cliente.borrar_resultado(primera_ruta)
        return rostros


class ReemplazadorRostrosServidorModelos:
    def __init__(self, cliente: ClienteServidorModelos) -> None:
        self._cliente = cliente

    def reemplazar_en_video(
        self,
        *,
        nombre_video: str,
        video_bytes: bytes,
        nombre_foto: str,
        foto_bytes: bytes,
        frame_referencia: int = 0,
        posicion_rostro: int = 0,
        modelo: str = "hyperswap_1a_256",
        modo_selector: str = "reference",
        distancia_rostro: float = 0.6,
    ) -> tuple[bytes, str]:
        try:
            resp = self._cliente.reemplazar_rostro(
                nombre_video,
                video_bytes,
                nombre_foto,
                foto_bytes,
                frame_referencia=frame_referencia,
                posicion_rostro=posicion_rostro,
                modelo=modelo,
                modo_selector=modo_selector,
                distancia_rostro=distancia_rostro,
            )
        except (ValidationError, ExternalGatewayError) as exc:
            if exc.code == "AI_CONTENT_REJECTED":
                raise ValidationError(
                    "El contenido fue rechazado por el filtro de seguridad (NSFW/política de uso).",
                    code="CONTENT_POLICY_VIOLATION",
                ) from exc
            raise

        ruta_archivo = str(resp.get("archivo") or "")
        try:
            resultado_bytes = self._cliente.descargar_resultado(ruta_archivo)
        finally:
            if ruta_archivo:
                self._cliente.borrar_resultado(ruta_archivo)
        return resultado_bytes, str(resp.get("modelo", modelo))
