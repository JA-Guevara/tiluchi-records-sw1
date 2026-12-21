"""Adaptadores falsos en memoria que cumplen los mismos puertos (LSP) para pruebas rápidas."""

from __future__ import annotations

import io
import json
import wave
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from typing import Any

from tiluchi.estudio_karaoke.domain.entidades import (
    EstiloKaraoke,
    OpcionesMezcla,
    PalabraSincronizada,
    PistasSeparadas,
    ResultadoTranscripcion,
    SegmentoLetra,
)
from tiluchi.produccion_videoclip.domain.entidades import (
    AnalisisAudio,
    EscenaGuion,
    SeccionAudio,
)
from tiluchi.reemplazo_facial.domain.entidades import RostroDetectado
from tiluchi.shared.domain.enums import EstiloMovimiento
from tiluchi.shared.domain.errores import ServiceUnavailableError, ValidationError


def construir_wav_prueba(duracion_segundos: float = 4.0, frecuencia_hz: int = 8000) -> bytes:
    nframes = int(duracion_segundos * frecuencia_hz)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(frecuencia_hz)
        w.writeframes(b"\x00\x00" * nframes)
    return buf.getvalue()


class RelojFalso:
    def __init__(self, inicial: datetime | None = None) -> None:
        self.actual = inicial or datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc)

    def ahora(self) -> datetime:
        return self.actual

    def avanzar(self, **kwargs: Any) -> datetime:
        self.actual = self.actual + timedelta(**kwargs)
        return self.actual


class EnviadorCorreoFalso:
    def __init__(self) -> None:
        self.envios: list[dict[str, Any]] = []

    def enviar_recuperacion(
        self, destinatario: str, token_plano: str, expira_en: datetime
    ) -> None:
        self.envios.append(
            {
                "destinatario": destinatario,
                "token": token_plano,
                "expira_en": expira_en,
            }
        )


class SeparadorVozFalso:
    def __init__(self, *, fallar_roformer: bool = False) -> None:
        self.fallar_roformer = fallar_roformer
        self.modelos_invocados: list[str] = []

    def separar(
        self, nombre_archivo: str, audio_bytes: bytes, *, modelo: str = "roformer"
    ) -> PistasSeparadas:
        self.modelos_invocados.append(modelo)
        if self.fallar_roformer and modelo == "roformer":
            raise ServiceUnavailableError("RoFormer ocupado", code="AI_MODEL_UNAVAILABLE")
        wav = construir_wav_prueba(2.0)
        return PistasSeparadas(
            voz_bytes=wav,
            instrumental_bytes=wav,
            modelo_usado=modelo,
            version_modelo="test-1.0",
        )


class TranscriptorFalso:
    def transcribir(
        self,
        nombre_archivo: str,
        audio_bytes: bytes,
        *,
        idioma: str | None = None,
        traducir: bool = False,
    ) -> ResultadoTranscripcion:
        segs = [
            SegmentoLetra(
                inicio=2.0,
                fin=4.5,
                texto="Hola mundo musical",
                palabras=[
                    PalabraSincronizada("Hola", 2.0, 2.7),
                    PalabraSincronizada("mundo", 2.7, 3.5),
                    PalabraSincronizada("musical", 3.5, 4.5),
                ],
            ),
            SegmentoLetra(
                inicio=5.0,
                fin=7.5,
                texto="Cantando en Tiluchi",
                palabras=[
                    PalabraSincronizada("Cantando", 5.0, 6.0),
                    PalabraSincronizada("en", 6.0, 6.4),
                    PalabraSincronizada("Tiluchi", 6.4, 7.5),
                ],
            ),
        ]
        segs_trad = (
            [
                SegmentoLetra(inicio=2.0, fin=4.5, texto="Hello musical world"),
                SegmentoLetra(inicio=5.0, fin=7.5, texto="Singing in Tiluchi"),
            ]
            if traducir
            else []
        )
        return ResultadoTranscripcion(
            idioma=idioma or "es",
            texto="Hola mundo musical. Cantando en Tiluchi.",
            segmentos=segs,
            texto_traducido="Hello musical world. Singing in Tiluchi." if traducir else None,
            segmentos_traducidos=segs_trad,
        )


class RenderizadorKaraokeFalso:
    def __init__(self) -> None:
        self.ultimo_ass: str = ""
        self.ultimas_opciones_mezcla: OpcionesMezcla | None = None

    def renderizar_video_karaoke(
        self,
        *,
        instrumental_bytes: bytes,
        subtitulos_ass: str,
        estilo: EstiloKaraoke,
        voz_guia_bytes: bytes | None = None,
        volumen_voz_guia: float = 0.0,
        fondo_bytes: bytes | None = None,
        fondo_extension: str | None = None,
    ) -> bytes:
        self.ultimo_ass = subtitulos_ass
        return b"FAKE_MP4_KARAOKE_" + subtitulos_ass[:40].encode("utf-8")

    def mezclar_interpretacion(
        self,
        *,
        instrumental_bytes: bytes,
        toma_bytes: bytes,
        toma_es_video: bool,
        opciones: OpcionesMezcla,
    ) -> tuple[bytes, str]:
        self.ultimas_opciones_mezcla = opciones
        if toma_es_video:
            return b"FAKE_MP4_PERFORMANCE", "video/mp4"
        return b"FAKE_MP3_FINAL_MIX", "audio/mpeg"


class DetectorRostrosFalso:
    def detectar(
        self,
        nombre_video: str,
        video_bytes: bytes,
        *,
        intervalo_segundos: float = 2.0,
        max_rostros: int = 12,
    ) -> list[RostroDetectado]:
        return [
            RostroDetectado(
                indice=0,
                frame_referencia=10,
                posicion_rostro=0,
                segundo=0.4,
                apariciones=8,
                confianza=0.97,
                bbox=[100.0, 80.0, 220.0, 240.0],
                miniatura_bytes=b"\xff\xd8\xffFAKE_JPEG_FACE_0",
            ),
            RostroDetectado(
                indice=1,
                frame_referencia=45,
                posicion_rostro=1,
                segundo=1.8,
                apariciones=5,
                confianza=0.92,
                bbox=[300.0, 90.0, 420.0, 250.0],
                miniatura_bytes=b"\xff\xd8\xffFAKE_JPEG_FACE_1",
            ),
        ]


class ReemplazadorRostrosFalso:
    def __init__(self, *, rechazar_nsfw: bool = False) -> None:
        self.rechazar_nsfw = rechazar_nsfw
        self.llamadas: list[dict[str, Any]] = []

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
        self.llamadas.append(
            {
                "nombre_video": nombre_video,
                "nombre_foto": nombre_foto,
                "frame_referencia": frame_referencia,
                "posicion_rostro": posicion_rostro,
                "modelo": modelo,
                "modo_selector": modo_selector,
                "distancia_rostro": distancia_rostro,
            }
        )
        if self.rechazar_nsfw:
            raise ValidationError(
                "El contenido fue rechazado por el filtro NSFW.",
                code="CONTENT_POLICY_VIOLATION",
            )
        return b"FAKE_SWAPPED_" + video_bytes[:20], modelo


class ProcesadorVideoFacialFalso:
    def __init__(self) -> None:
        self.marcas_aplicadas: list[str] = []

    def extraer_fotograma_video(self, video_bytes: bytes, *, frame_indice: int = 0) -> bytes:
        return f"FAKE_FRAME_{frame_indice}".encode("utf-8")

    def aplicar_marca_agua_ia(
        self, video_bytes: bytes, *, etiqueta: str = "Generado con IA"
    ) -> bytes:
        self.marcas_aplicadas.append(etiqueta)
        return b"WATERMARKED_IA:" + video_bytes


class AnalizadorAudioFalso:
    def analizar(
        self,
        nombre_archivo: str,
        audio_bytes: bytes,
        *,
        duracion_conocida: float | None = None,
    ) -> AnalisisAudio:
        return AnalisisAudio(
            duracion_segundos=duracion_conocida or 18.0,
            bpm=120.0,
            energia_promedio=0.65,
            secciones=[
                SeccionAudio("Intro", 0.0, 6.0, 0.4, es_estribillo=False),
                SeccionAudio("Estribillo", 6.0, 12.0, 0.85, es_estribillo=True),
                SeccionAudio("Estribillo Final", 12.0, 18.0, 0.9, es_estribillo=True),
            ],
        )


class GuionistaFalso:
    def proponer_escenas(
        self,
        *,
        idea: str,
        estilo_visual: str,
        analisis: AnalisisAudio,
        movimiento_defecto: EstiloMovimiento,
    ) -> list[EscenaGuion]:
        return [
            EscenaGuion(
                indice=idx,
                titulo=f"Escena {idx + 1} - {sec.etiqueta}",
                descripcion=f"{idea} ({sec.etiqueta})",
                prompt_visual=f"{idea}, {estilo_visual}, shot {idx + 1}",
                inicio_segundos=sec.inicio,
                fin_segundos=sec.fin,
                movimiento=movimiento_defecto,
            )
            for idx, sec in enumerate(analisis.secciones)
        ]


class GeneradorImagenFalso:
    def __init__(self) -> None:
        self.contador = 0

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
        self.contador += 1
        sem = semilla if semilla is not None else 1000 + self.contador
        return f"FAKE_PNG_{ancho}x{alto}_{sem}".encode("utf-8"), sem


class AnimadorSvdFalso:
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
        return b"FAKE_SVD_CLIP_" + imagen_bytes[:16]


class CompositorVideoclipFalso:
    def __init__(self) -> None:
        self.ultimo_srt: str | None = None

    def animar_imagen_estatica(
        self,
        *,
        imagen_bytes: bytes,
        duracion_segundos: float,
        movimiento: EstiloMovimiento,
        ancho: int,
        alto: int,
        escena_indice: int = 0,
        bpm: float = 120.0,
        es_estribillo: bool = False,
    ) -> bytes:
        return f"FAKE_CLIP_{movimiento.value}_{ancho}x{alto}".encode("utf-8")

    def adaptar_clip_animado(
        self,
        *,
        clip_bytes: bytes,
        duracion_segundos: float,
        ancho: int,
        alto: int,
        escena_indice: int = 0,
        bpm: float = 120.0,
        es_estribillo: bool = False,
    ) -> bytes:
        return f"FAKE_ADAPTED_{ancho}x{alto}_".encode("utf-8") + clip_bytes[:12]

    def componer_videoclip(
        self,
        *,
        clips_bytes: list[bytes],
        audio_bytes: bytes,
        subtitulos_srt: str | None = None,
        ancho: int = 768,
        alto: int = 432,
    ) -> bytes:
        self.ultimo_srt = subtitulos_srt
        return f"FAKE_VIDEOCLIP_{len(clips_bytes)}_{ancho}x{alto}".encode("utf-8")


class ProveedorLLMFalso:
    def __init__(self) -> None:
        self.ultimos_permitir_ollama: list[bool] = []

    def responder(
        self,
        mensajes: list[dict[str, str]],
        *,
        permitir_ollama: bool = True,
        formato_json: bool = False,
    ) -> tuple[str, str]:
        self.ultimos_permitir_ollama.append(permitir_ollama)
        proveedor = "ollama" if permitir_ollama else "gemini"
        if formato_json:
            ultimo = mensajes[-1]["content"].lower()
            if "publicar" in ultimo:
                return (
                    json.dumps(
                        {
                            "titulo": "Lanzamiento Estelar — TiluchiRecords",
                            "descripcion": "Video oficial producido con IA local.",
                            "etiquetas": ["musica", "bolivia", "videoclip"],
                        }
                    ),
                    proveedor,
                )
            return (
                json.dumps(
                    {
                        "escenas": [
                            {
                                "titulo": "Amanecer en la ciudad",
                                "descripcion": "Plano aéreo sobre Santa Cruz.",
                                "prompt_visual": "aerial sunrise over tropical city, cinematic",
                                "movimiento": "paneo",
                            },
                            {
                                "titulo": "Escenario iluminado",
                                "descripcion": "Coro energético con luces cálidas.",
                                "prompt_visual": "concert stage golden lights, dramatic",
                                "movimiento": "zoom",
                            },
                        ]
                    }
                ),
                proveedor,
            )
        return "Aquí tienes una sugerencia creativa para tu proyecto musical.", proveedor

    def responder_stream(
        self,
        mensajes: list[dict[str, str]],
        *,
        permitir_ollama: bool = True,
    ) -> tuple[AsyncIterator[str], str]:
        self.ultimos_permitir_ollama.append(permitir_ollama)
        proveedor = "ollama" if permitir_ollama else "gemini"

        async def _gen() -> AsyncIterator[str]:
            for parte in ("Idea ", "creativa ", "en vivo."):
                yield parte

        return _gen(), proveedor


class MonitorIALocalFalso:
    def estado_servidor_modelos(self) -> dict[str, Any]:
        return {"disponible": True, "estado": "ok", "version": "1.0.0", "gpu": "RTX 3050 Ti", "ocupado": False}

    def modelos_disponibles(self) -> list[dict[str, Any]]:
        return [{"ia": "roformer", "modelo": "model_bs_roformer_ep_317_sdr_12.9755.ckpt", "descargado": True}]

    def estado_ollama(self) -> dict[str, Any]:
        return {"disponible": True, "modelos": ["qwen3:4b"]}


class MedidorDuracionFalso:
    def medir(self, contenido: bytes, tipo_mime: str) -> float:
        try:
            with wave.open(io.BytesIO(contenido), "rb") as wav:
                return wav.getnframes() / wav.getframerate()
        except (wave.Error, EOFError):
            return 4.0


class DisponibilidadIAFalsa:
    """Simula si el servidor de modelos de ia-local está encendido."""

    def __init__(self, encendida: bool = True) -> None:
        self.encendida = encendida

    def servidor_modelos_disponible(self) -> bool:
        return self.encendida


class CanalPushFalso:
    """Canal push que no sale a internet: guarda lo enviado y puede simular errores."""

    def __init__(self, canal: Any, *, encendido: bool = True) -> None:
        from tiluchi.notificaciones.domain.entidades import ResultadoEnvio

        self.canal = canal
        self.encendido = encendido
        self.enviados: list[tuple[Any, Any]] = []
        self.respuestas: list[Any] = []  # ResultadoEnvio a devolver en orden; vacío = éxito
        self._exito = ResultadoEnvio(ok=True)

    def habilitado(self) -> bool:
        return self.encendido

    def enviar(self, dispositivo: Any, mensaje: Any) -> Any:
        self.enviados.append((dispositivo, mensaje))
        return self.respuestas.pop(0) if self.respuestas else self._exito
