"""Enciende el servidor:  python -m servidor   (lo hace ia-encender.ps1)."""

import os
import sys
from pathlib import Path

import uvicorn

from servidor import config
from servidor.gpu import descripcion_gpu, preparar_cuda_windows

# ffmpeg.exe vive en .venv\Scripts: visible también para los subprocesos (FaceFusion)
os.environ["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}"
preparar_cuda_windows()
print(f"[servidor de modelos] http://127.0.0.1:{config.PUERTO}  ·  documentación: /docs", flush=True)
print(f"[servidor de modelos] GPU: {descripcion_gpu()}", flush=True)
uvicorn.run(
    "servidor.app:app",
    host="127.0.0.1",
    port=config.PUERTO,
    log_level="info",
    access_log=True,
)
