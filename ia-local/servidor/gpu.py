"""Manejo de la GPU de 4 GB: CUDA en Windows, liberar Ollama antes de lo pesado y vaciar la caché."""

import gc
import json
import os
import urllib.request
from pathlib import Path


_cuda_preparado = False


def preparar_cuda_windows() -> None:
    """Hace visibles las DLL de CUDA que trae PyTorch, también para FaceFusion (subproceso)."""
    global _cuda_preparado
    if os.name != "nt" or _cuda_preparado:
        return
    try:
        import torch

        carpeta = Path(torch.__file__).parent / "lib"
        if carpeta.is_dir():
            os.add_dll_directory(str(carpeta))
            ruta_str = str(carpeta)
            path_actual = os.environ.get("PATH", "")
            if ruta_str not in path_actual.split(os.pathsep):
                os.environ["PATH"] = f"{ruta_str}{os.pathsep}{path_actual}"
        _cuda_preparado = True
    except Exception:  # noqa: BLE001 - sin torch el motor sigue en CPU
        pass


def liberar_ollama(url: str) -> None:
    """Pide a Ollama que descargue sus modelos de la GPU (keep_alive=0). Si está apagado, no pasa nada."""
    try:
        with urllib.request.urlopen(f"{url}/api/ps", timeout=3) as respuesta:
            cargados = [m.get("name") for m in json.load(respuesta).get("models", [])]
        for modelo in cargados:
            cuerpo = json.dumps({"model": modelo, "keep_alive": 0}).encode("utf-8")
            peticion = urllib.request.Request(
                f"{url}/api/generate", data=cuerpo, headers={"Content-Type": "application/json"}
            )
            urllib.request.urlopen(peticion, timeout=30).close()
            print(f"[motor] GPU liberada de Ollama ({modelo})", flush=True)
    except Exception:  # noqa: BLE001
        pass


def vaciar_cache() -> None:
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # noqa: BLE001
        pass


def descripcion_gpu() -> str:
    try:
        import torch

        if torch.cuda.is_available():
            propiedades = torch.cuda.get_device_properties(0)
            return f"{propiedades.name} ({propiedades.total_memory / 1024**3:.1f} GB)"
        return "sin CUDA (se usará CPU)"
    except Exception:  # noqa: BLE001
        return "PyTorch no instalado"
