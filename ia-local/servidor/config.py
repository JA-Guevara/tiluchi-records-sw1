"""Qué modelo usa cada IA y en qué carpeta vive. Cada valor se puede cambiar con una variable de entorno."""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent  # ia-local


def _carpeta(nombre: str) -> Path:
    ruta = RAIZ / nombre
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def _texto(clave: str, defecto: str) -> str:
    return os.getenv(clave, defecto)


# --- Carpetas: una por IA ---
CARPETA_ROFORMER = _carpeta("roformer")
CARPETA_DEMUCS = _carpeta("demucs")
CARPETA_WHISPER = _carpeta("whisper")
CARPETA_FACEFUSION = RAIZ / "facefusion"  # programa FaceFusion + sus modelos (lo clona ia-instalar.ps1)
CARPETA_STABLE_DIFFUSION = _carpeta("stable-diffusion")
CARPETA_SVD = _carpeta("svd")
CARPETA_RESULTADOS = RAIZ / ".resultados"  # archivos generados, se borran solos

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
os.environ.setdefault("HF_HOME", str(RAIZ / ".cache" / "huggingface"))
os.environ.setdefault("TORCH_HOME", str(CARPETA_DEMUCS))

# --- Modelos ---
ROFORMER_MODELO = _texto("ROFORMER_MODELO", "vocals_mel_band_roformer.ckpt")
DEMUCS_MODELO = _texto("DEMUCS_MODELO", "htdemucs")
WHISPER_MODELO = _texto("WHISPER_MODELO", "large-v3-turbo")
WHISPER_DISPOSITIVO = _texto("WHISPER_DISPOSITIVO", "cuda")      # si falta VRAM: cpu
WHISPER_COMPUTO = _texto("WHISPER_COMPUTO", "int8_float16")     # en cpu: int8
FACEFUSION_COMMIT = "72470819a0373be3388b3929c8f8f311f418fc3c"   # FaceFusion 3.9.1
FACEFUSION_MODELO = _texto("FACEFUSION_MODELO", "hyperswap_1a_256")
FACEFUSION_MODELOS = ("hyperswap_1a_256", "hyperswap_1b_256", "hyperswap_1c_256", "inswapper_128", "inswapper_128_fp16")
FACEFUSION_PROVEEDOR = _texto("FACEFUSION_PROVEEDOR", "auto")    # cuda | cpu
SD_MODELO = _texto("SD_MODELO", "stable-diffusion-v1-5/stable-diffusion-v1-5")
SVD_MODELO = _texto("SVD_MODELO", "stabilityai/stable-video-diffusion-img2vid-xt")

# --- Servicio ---
PUERTO = int(_texto("SERVIDOR_PUERTO", "8100"))
OLLAMA_URL = _texto("OLLAMA_BASE_URL", "http://127.0.0.1:11434")  # para pedirle que suelte la GPU
HORAS_RESULTADOS = float(_texto("RESULTADOS_HORAS", "2"))
FACEFUSION_TIMEOUT_SEGUNDOS = int(_texto("FACEFUSION_TIMEOUT_SEGUNDOS", "1800"))
DEMUCS_TIMEOUT_SEGUNDOS = int(_texto("DEMUCS_TIMEOUT_SEGUNDOS", "1800"))

CATALOGO = [
    {"ia": "RoFormer", "modelo": ROFORMER_MODELO, "carpeta": "roformer", "endpoint": "POST /audio/separar (modelo=roformer)"},
    {"ia": "Demucs", "modelo": DEMUCS_MODELO, "carpeta": "demucs", "endpoint": "POST /audio/separar (modelo=demucs)"},
    {"ia": "Whisper", "modelo": WHISPER_MODELO, "carpeta": "whisper", "endpoint": "POST /audio/transcribir"},
    {"ia": "FaceFusion", "modelo": FACEFUSION_MODELO, "carpeta": "facefusion", "endpoint": "POST /rostros/detectar · POST /rostros/reemplazar"},
    {"ia": "Stable Diffusion", "modelo": SD_MODELO, "carpeta": "stable-diffusion", "endpoint": "POST /imagenes/generar"},
    {"ia": "SVD", "modelo": SVD_MODELO, "carpeta": "svd", "endpoint": "POST /video/animar"},
]
