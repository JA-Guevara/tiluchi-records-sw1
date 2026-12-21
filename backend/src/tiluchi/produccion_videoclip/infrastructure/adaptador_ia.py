"""Adaptadores HTTP hacia ia-local para imágenes (SD 1.5) y animación (SVD-XT) con limpieza RNF-06."""

from __future__ import annotations

from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)


class GeneradorImagenServidorModelos:
    def __init__(self, cliente: ClienteServidorModelos) -> None:
        self._cliente = cliente

    def generar(
        self,
        *,
        prompt: str,
        negative_prompt: str,
        ancho: int,
        alto: int,
        pasos: int = 24,
        semilla: int | None = None,
    ) -> tuple[bytes, int]:
        resp = self._cliente.generar_imagen(
            prompt=prompt,
            negative_prompt=negative_prompt,
            ancho=ancho,
            alto=alto,
            pasos=pasos,
            semilla=semilla,
        )
        ruta = str(resp.get("archivo") or "")
        semilla_real = int(
            resp["semilla"]
            if resp.get("semilla") is not None
            else (semilla if semilla is not None else 42)
        )
        try:
            contenido = self._cliente.descargar_resultado(ruta)
        finally:
            if ruta:
                self._cliente.borrar_resultado(ruta)
        return contenido, semilla_real


class AnimadorEscenaServidorModelos:
    def __init__(self, cliente: ClienteServidorModelos) -> None:
        self._cliente = cliente

    def animar_con_svd(
        self,
        *,
        nombre_imagen: str,
        imagen_bytes: bytes,
        ancho: int,
        alto: int,
        cuadros: int = 24,
        fps: int = 12,
        semilla: int | None = None,
        prompt: str | None = None,
    ) -> bytes:
        resp = self._cliente.animar_video(
            nombre_imagen,
            imagen_bytes,
            cuadros=cuadros,
            fps=fps,
            ancho=ancho,
            alto=alto,
            semilla=semilla,
            prompt=prompt,
        )
        ruta = str(resp.get("archivo") or "")
        try:
            return self._cliente.descargar_resultado(ruta)
        finally:
            if ruta:
                self._cliente.borrar_resultado(ruta)
