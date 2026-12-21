"""Servidor de modelos de IA local (FastAPI · http://127.0.0.1:8100 · documentación interactiva en /docs).

Igual que Ollama, no sabe quién lo consume ni para qué: recibe archivos y parámetros técnicos,
ejecuta el modelo pedido y devuelve el resultado crudo. Las decisiones (qué modelo usar, qué hacer
si falla, cómo combinar resultados) las toma el cliente.

Única responsabilidad además de la inferencia: cuidar la GPU (una petición de GPU a la vez,
pedir a Ollama que suelte su modelo antes y liberar la memoria al terminar).
"""

import re
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from servidor import __version__, archivos, config, gpu, ia, medios
from servidor.errores import ContenidoRechazado, ModeloNoInstalado

gpu.preparar_cuda_windows()
medios.preparar_ffmpeg()
app = FastAPI(title="Servidor de modelos IA local", version=__version__,
              description="Modelos de audio, rostros, imagen y video expuestos por HTTP.")
_gpu = threading.Lock()
_EXTENSIONES_PESOS = {".ckpt", ".onnx", ".pth", ".th", ".bin", ".safetensors", ".pt"}
_EXTENSIONES_VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
_EXTENSIONES_IMAGEN = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def extension_resultado(ruta_destino: Path) -> str:
    """FaceFusion exige que la salida sea del mismo tipo que el destino: imagen -> imagen, video -> video."""
    sufijo = ruta_destino.suffix.lower()
    if sufijo in _EXTENSIONES_VIDEO or sufijo in _EXTENSIONES_IMAGEN:
        return sufijo
    return ".mp4"


def _log_gpu(mensaje: str) -> None:
    hora = datetime.now().strftime("%H:%M:%S")
    print(f"[{hora}] [GPU:{config.PUERTO}] {mensaje}", flush=True)


@app.middleware("http")
async def _registrar_peticiones(request: Request, call_next):
    ruta = request.url.path
    silenciosa = ruta in {"/salud", "/modelos"}
    inicio = time.perf_counter()
    if not silenciosa:
        _log_gpu(f"--> {request.method} {ruta}")
    respuesta = await call_next(request)
    duracion = time.perf_counter() - inicio
    if not silenciosa or respuesta.status_code >= 400:
        _log_gpu(f"<-- {request.method} {ruta} {respuesta.status_code} ({duracion:.1f}s)")
    return respuesta


def _usar(nombre: str, accion, **parametros):
    """Crea el modelo, lo usa y lo suelta de la GPU."""
    inicio = time.perf_counter()
    _log_gpu(f"Cargando modelo '{nombre}' en GPU...")
    modelo = ia.FABRICAS[nombre](**parametros)
    try:
        resultado = accion(modelo)
        _log_gpu(f"Modelo '{nombre}' finalizado en {time.perf_counter() - inicio:.1f}s (VRAM liberada)")
        return resultado
    except Exception as exc:
        _log_gpu(f"Error en '{nombre}' tras {time.perf_counter() - inicio:.1f}s: {exc.__class__.__name__}")
        raise
    finally:
        soltar = getattr(modelo, "release", None)
        if callable(soltar):
            soltar()


def _atender(trabajo, carpeta: Optional[Path] = None, conservar: bool = True):
    """Ejecuta en la GPU de a uno y traduce los errores a respuestas HTTP."""
    exito = False
    try:
        with _gpu:
            gpu.liberar_ollama(config.OLLAMA_URL)
            try:
                resultado = trabajo()
                exito = True
                return resultado
            finally:
                gpu.vaciar_cache()
    except ContenidoRechazado as error:
        raise HTTPException(status_code=422, detail={"codigo": "contenido_rechazado", "mensaje": str(error)}) from error
    except ModeloNoInstalado as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except TimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"{error.__class__.__name__}: {error}"[-2000:]) from error
    finally:
        if carpeta is not None:
            if conservar and exito:
                archivos.borrar_entrada(carpeta)
            else:
                shutil.rmtree(carpeta, ignore_errors=True)


def _exigir_facefusion() -> None:
    if not (config.CARPETA_FACEFUSION / "facefusion.py").is_file():
        raise ModeloNoInstalado("FaceFusion no está instalado (ia-instalar.ps1)")


# ------------------------------------------------------------------ estado

@app.get("/salud", summary="Estado del servidor")
def salud():
    return {"estado": "ok", "version": __version__, "gpu": gpu.descripcion_gpu(), "ocupado": _gpu.locked()}


@app.get("/modelos", summary="Modelos disponibles y si están descargados")
def modelos():
    lista = []
    for item in config.CATALOGO:
        carpeta = config.RAIZ / item["carpeta"]
        if item["carpeta"] == "facefusion":
            instalado_ff = (carpeta / "facefusion.py").is_file()
            carpeta = carpeta / ".assets" / "models"
        else:
            instalado_ff = True
        archivos_carpeta = [f for f in carpeta.rglob("*") if f.is_file()] if carpeta.is_dir() else []
        tamano = sum(f.stat().st_size for f in archivos_carpeta if not f.is_symlink())
        if item["carpeta"] == "facefusion":
            modelo_swapper = carpeta / f"{config.FACEFUSION_MODELO}.onnx"
            tiene_pesos = modelo_swapper.is_file() and modelo_swapper.stat().st_size > 0
        else:
            tiene_pesos = any(f.suffix.lower() in _EXTENSIONES_PESOS and f.stat().st_size > 0 for f in archivos_carpeta)
        lista.append({**item, "descargado": bool(instalado_ff and tiene_pesos), "tamano_gb": round(tamano / 1024**3, 2)})
    return {"modelos": lista}


# ------------------------------------------------------------------ audio

@app.post("/audio/separar", summary="RoFormer o Demucs: separa la voz del resto del audio")
def separar_audio(archivo: UploadFile = File(...), modelo: Literal["roformer", "demucs"] = Form("roformer")):
    identificador, carpeta = archivos.nueva_carpeta()
    entrada = archivos.guardar_subida(archivo, carpeta, "audio")

    def trabajo():
        wav = medios.extract_audio_to_wav(str(entrada), str(carpeta / "entrada"))
        pistas = _usar(modelo, lambda m: m.separate(wav, str(carpeta / "entrada" / "salida")))
        shutil.move(pistas["vocals"], carpeta / "voz.wav")
        shutil.move(pistas["instrumental"], carpeta / "instrumental.wav")
        return {"modelo": modelo, "version_modelo": pistas.get("model"),
                "archivos": {"voz": archivos.url(identificador, "voz.wav"),
                             "instrumental": archivos.url(identificador, "instrumental.wav")}}

    return _atender(trabajo, carpeta)


@app.post("/audio/transcribir", summary="Whisper: texto con el tiempo de cada segmento y palabra")
def transcribir_audio(archivo: UploadFile = File(...),
                      idioma: Optional[str] = Form(None, description="Código ISO (es, en...). Vacío = detección automática"),
                      traducir: bool = Form(False, description="Agregar traducción al inglés")):
    _, carpeta = archivos.nueva_carpeta()
    entrada = archivos.guardar_subida(archivo, carpeta, "audio")

    def trabajo():
        wav = medios.extract_audio_to_wav(str(entrada), str(carpeta / "entrada"))
        return _usar("whisper", lambda m: m.transcribe(wav, translate=traducir, language=idioma or None))

    return _atender(trabajo, carpeta, conservar=False)


# ------------------------------------------------------------------ rostros

@app.post("/rostros/detectar", summary="FaceFusion: detecta y agrupa los rostros de un video")
def detectar_rostros(video: UploadFile = File(...),
                     intervalo_segundos: float = Form(2.0, ge=0.5, le=30, description="Cada cuántos segundos se toma una muestra"),
                     max_rostros: int = Form(12, ge=1, le=50)):
    identificador, carpeta = archivos.nueva_carpeta()
    entrada = archivos.guardar_subida(video, carpeta, "video")

    def trabajo():
        _exigir_facefusion()
        detectados = _usar("facefusion_detector", lambda m: m.analyze(str(entrada), str(carpeta)),
                           intervalo_segundos=intervalo_segundos, max_rostros=max_rostros)
        rostros = [{
            "id": r["id"],
            "frame_referencia": r["referenceFrameNumber"],
            "posicion_rostro": r["referenceFacePosition"],
            "segundo": r["timestampSeconds"],
            "apariciones": r["appearanceCount"],
            "confianza": r["confidence"],
            "bbox": r.get("boundingBox"),
            "miniatura_url": archivos.url(identificador, Path(r["thumbnailPath"]).name),
        } for r in detectados]
        return {"cantidad": len(rostros), "rostros": rostros}

    return _atender(trabajo, carpeta)


@app.post("/rostros/reemplazar", summary="FaceFusion: reemplaza un rostro del video por el de una foto")
def reemplazar_rostro(video: UploadFile = File(...), foto: UploadFile = File(...),
                      frame_referencia: int = Form(0, ge=0), posicion_rostro: int = Form(0, ge=0),
                      modelo: str = Form(config.FACEFUSION_MODELO, description=", ".join(config.FACEFUSION_MODELOS)),
                      modo_selector: Literal["reference", "one", "many"] = Form("reference"),
                      distancia_rostro: float = Form(0.6, ge=0.1, le=1.5)):
    if modelo not in config.FACEFUSION_MODELOS:
        raise HTTPException(status_code=400, detail=f"modelo debe ser uno de: {', '.join(config.FACEFUSION_MODELOS)}")
    identificador, carpeta = archivos.nueva_carpeta()
    ruta_video = archivos.guardar_subida(video, carpeta, "video")
    ruta_foto = archivos.guardar_subida(foto, carpeta, "foto")
    nombre = f"resultado{extension_resultado(ruta_video)}"

    def trabajo():
        _exigir_facefusion()
        _usar("facefusion_reemplazo", lambda m: m.swap(
            str(ruta_foto), str(ruta_video), str(carpeta / nombre),
            reference_frame_number=frame_referencia, reference_face_position=posicion_rostro,
            selector_mode=modo_selector, reference_face_distance=distancia_rostro), modelo=modelo)
        return {"modelo": modelo, "archivo": archivos.url(identificador, nombre)}

    return _atender(trabajo, carpeta)


# ------------------------------------------------------------------ imagen y video

class PeticionImagen(BaseModel):
    prompt: str = Field(..., min_length=1)
    negative_prompt: Optional[str] = None
    ancho: int = Field(512, ge=256, le=1024)
    alto: int = Field(512, ge=256, le=1024)
    pasos: int = Field(25, ge=1, le=100)
    guia: float = Field(7.5, ge=0, le=20, description="guidance_scale")
    semilla: Optional[int] = Field(None, description="Misma semilla y parámetros = misma imagen")


@app.post("/imagenes/generar", summary="Stable Diffusion: genera una imagen a partir de un texto")
def generar_imagen(peticion: PeticionImagen):
    identificador, carpeta = archivos.nueva_carpeta()

    def trabajo():
        datos = _usar("stable_diffusion", lambda m: m.generar(
            peticion.prompt, str(carpeta / "imagen.png"), negative_prompt=peticion.negative_prompt,
            ancho=peticion.ancho, alto=peticion.alto, pasos=peticion.pasos, guia=peticion.guia, semilla=peticion.semilla))
        return {"modelo": config.SD_MODELO, **datos, "archivo": archivos.url(identificador, "imagen.png")}

    return _atender(trabajo, carpeta)


def _tiene_pesos(carpeta: Path) -> bool:
    return any(
        f.suffix.lower() in {".safetensors", ".bin", ".ckpt"} and f.stat().st_size > 0
        for f in carpeta.rglob("*")
        if f.is_file()
    ) if carpeta.is_dir() else False


@app.post("/video/animar", summary="Anima una imagen con IA (SVD-XT o Stable Diffusion Img2Img)")
def animar_video(imagen: UploadFile = File(...),
                 cuadros: int = Form(24, ge=2, le=48), motion_bucket_id: int = Form(127, ge=1, le=255),
                 fps: int = Form(12, ge=1, le=30), pasos: int = Form(12, ge=1, le=50),
                 ancho: int = Form(768, ge=256, le=1024), alto: int = Form(432, ge=256, le=1024),
                 semilla: Optional[int] = Form(None),
                 prompt: Optional[str] = Form(None),
                 intensidad: float = Form(0.34, ge=0.15, le=0.65)):
    identificador, carpeta = archivos.nueva_carpeta()
    entrada = archivos.guardar_subida(imagen, carpeta, "imagen")

    def trabajo():
        tiene_svd = any(config.CARPETA_SVD.rglob("*.safetensors"))
        if tiene_svd:
            lista, datos = _usar("svd", lambda m: m.animar(
                str(entrada), cuadros=cuadros, motion_bucket_id=motion_bucket_id, fps=fps, pasos=pasos,
                ancho=ancho, alto=alto, semilla=semilla))
            modelo_usado = config.SVD_MODELO
        elif _tiene_pesos(config.CARPETA_STABLE_DIFFUSION):
            lista, datos = _usar("animacion_sd", lambda m: m.animar(
                str(entrada), cuadros=cuadros, motion_bucket_id=motion_bucket_id, fps=fps, pasos=pasos,
                ancho=ancho, alto=alto, semilla=semilla, prompt=prompt, intensidad=intensidad))
            modelo_usado = config.SD_MODELO
        else:
            raise ModeloNoInstalado("No hay modelo de animación descargado (SVD ni Stable Diffusion).")
        medios.codificar_cuadros(lista, datos.get("fps", fps), str(carpeta / "video.mp4"))
        return {"modelo": modelo_usado, **datos, "archivo": archivos.url(identificador, "video.mp4")}

    return _atender(trabajo, carpeta)


# ------------------------------------------------------------------ archivos generados

_ID = re.compile(r"^[0-9a-f]{32}$")


def _ruta(identificador: str, nombre: Optional[str] = None) -> Path:
    if not _ID.match(identificador) or (nombre is not None and (Path(nombre).name != nombre or nombre in {"", ".", "..", "entrada"})):
        raise HTTPException(status_code=404, detail="No existe")
    base = (config.CARPETA_RESULTADOS / identificador).resolve()
    ruta = (base / nombre).resolve() if nombre is not None else base
    if nombre is not None and ruta.parent != base:
        raise HTTPException(status_code=404, detail="No existe")
    if not ruta.exists() or (nombre is not None and not ruta.is_file()):
        raise HTTPException(status_code=404, detail="No existe o ya expiró")
    return ruta


@app.get("/resultados/{identificador}/{nombre}", summary="Descargar un archivo generado")
def descargar(identificador: str, nombre: str):
    return FileResponse(_ruta(identificador, nombre), filename=nombre)


@app.delete("/resultados/{identificador}", summary="Borrar los archivos de una petición")
def borrar(identificador: str):
    shutil.rmtree(_ruta(identificador), ignore_errors=True)
    return {"borrado": identificador}
