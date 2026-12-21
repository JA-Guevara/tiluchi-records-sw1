"""Adaptadores HTTP hacia ia-local para estudio_karaoke (limpian /resultados/{id} · RNF-06)."""

from __future__ import annotations

from tiluchi.estudio_karaoke.domain.entidades import (
    PistasSeparadas,
    ResultadoTranscripcion,
    SegmentoLetra,
)
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)


class SeparadorServidorModelos:
    def __init__(self, cliente: ClienteServidorModelos) -> None:
        self._cliente = cliente

    def separar(
        self,
        nombre_archivo: str,
        audio_bytes: bytes,
        *,
        modelo: str = "roformer",
    ) -> PistasSeparadas:
        resp = self._cliente.separar_audio(nombre_archivo, audio_bytes, modelo=modelo)
        archivos = resp.get("archivos", {})
        ruta_voz = str(archivos.get("voz", ""))
        ruta_inst = str(archivos.get("instrumental", ""))
        try:
            voz = self._cliente.descargar_resultado(ruta_voz)
            instrumental = self._cliente.descargar_resultado(ruta_inst)
        finally:
            if ruta_voz:
                self._cliente.borrar_resultado(ruta_voz)
            elif ruta_inst:
                self._cliente.borrar_resultado(ruta_inst)

        return PistasSeparadas(
            voz_bytes=voz,
            instrumental_bytes=instrumental,
            modelo_usado=str(resp.get("modelo", modelo)),
            version_modelo=str(resp.get("version_modelo", "")),
        )


class TranscriptorServidorModelos:
    def __init__(self, cliente: ClienteServidorModelos) -> None:
        self._cliente = cliente

    def transcribir(
        self,
        nombre_archivo: str,
        audio_bytes: bytes,
        *,
        idioma: str | None = None,
        traducir: bool = False,
    ) -> ResultadoTranscripcion:
        resp = self._cliente.transcribir_audio(
            nombre_archivo, audio_bytes, idioma=idioma, traducir=traducir
        )
        segs = [
            SegmentoLetra.desde_dict(item)
            for item in (resp.get("segments") or [])
            if isinstance(item, dict)
        ]
        segs_trad = [
            SegmentoLetra.desde_dict(item)
            for item in (resp.get("translatedSegments") or [])
            if isinstance(item, dict)
        ]
        return ResultadoTranscripcion(
            idioma=str(resp.get("language") or idioma or "es"),
            texto=str(resp.get("text") or ""),
            segmentos=segs,
            texto_traducido=str(resp["translatedText"]) if resp.get("translatedText") else None,
            segmentos_traducidos=segs_trad,
        )
