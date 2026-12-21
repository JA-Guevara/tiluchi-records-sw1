"""Descarga los modelos, cada uno en la carpeta de su IA (una sola vez).

Uso:  python -m servidor.descargar                 (todas menos SVD)
      python -m servidor.descargar whisper facefusion
      python -m servidor.descargar svd              (opcional; requiere HF_TOKEN y aceptar la licencia)
"""

import argparse
import gc
import os
import shutil
import subprocess
import sys

from servidor import config

IAS = ("roformer", "demucs", "whisper", "facefusion", "stable_diffusion", "svd")


def roformer():
    from audio_separator.separator import Separator

    Separator(model_file_dir=str(config.CARPETA_ROFORMER), output_dir=str(config.CARPETA_ROFORMER)).load_model(
        model_filename=config.ROFORMER_MODELO
    )


def demucs():
    # demucs 4.1.0 lee HF_HUB_CACHE al importar huggingface_hub: se ejecuta en subproceso para guardar en demucs/
    env = {
        **os.environ,
        "HF_HOME": str(config.CARPETA_DEMUCS),
        "HUGGINGFACE_HUB_CACHE": str(config.CARPETA_DEMUCS),
        "TORCH_HOME": str(config.CARPETA_DEMUCS),
    }
    script = (
        "import gc, sys; from demucs.pretrained import get_model; "
        "modelo = get_model(sys.argv[1]); del modelo; gc.collect()"
    )
    codigo = subprocess.call([sys.executable, "-c", script, config.DEMUCS_MODELO], env=env)
    if codigo != 0:
        raise RuntimeError(f"Demucs terminó con código {codigo}")


def whisper():
    from faster_whisper import WhisperModel

    modelo = WhisperModel(config.WHISPER_MODELO, device="cpu", compute_type="int8", download_root=str(config.CARPETA_WHISPER))
    del modelo
    gc.collect()


_SCRIPT_FACEFUSION = r"""
import sys
sys.path.insert(0, ".")
from facefusion import state_manager
from facefusion import content_analyser, face_classifier, face_detector, face_landmarker, face_masker, face_recognizer
from facefusion.processors.modules.face_swapper import core as face_swapper

valores = {
    "face_detector_model": "yolo_face", "face_detector_size": "640x640", "face_detector_margin": [0, 0, 0, 0],
    "face_detector_angles": [0], "face_detector_score": 0.5,
    "face_landmarker_model": "2dfan4", "face_landmarker_score": 0.5,
    "face_occluder_model": "xseg_1", "face_parser_model": "bisenet_resnet_34",
    "voice_extractor_model": "kim_vocal_2",
    "face_swapper_model": sys.argv[1], "face_swapper_pixel_boost": "256x256",
    "execution_device_ids": ["0"], "execution_providers": ["cpu"],
    "download_providers": ["github", "huggingface"], "download_scope": "lite", "log_level": "info",
}
for clave, valor in valores.items():
    state_manager.init_item(clave, valor)

fallos = [m.__name__ for m in (content_analyser, face_detector, face_landmarker, face_recognizer, face_classifier, face_masker)
          if not m.pre_check()]
for modelo in sys.argv[1:]:
    state_manager.set_item("face_swapper_model", modelo)
    if not face_swapper.pre_check():
        fallos.append(modelo)
if fallos:
    sys.exit("No se pudieron descargar: " + ", ".join(fallos))
"""


def facefusion():
    # Solo los modelos que usa el servidor (FaceFusion "force-download" bajaría los de todas sus herramientas, ~10 GB)
    entrada = config.CARPETA_FACEFUSION / "facefusion.py"
    if not entrada.is_file():
        raise RuntimeError("FaceFusion no está instalado (ia-instalar.ps1 lo clona)")
    modelos = [config.FACEFUSION_MODELO] + [m for m in ("inswapper_128_fp16",) if m != config.FACEFUSION_MODELO]
    codigo = subprocess.call([sys.executable, "-c", _SCRIPT_FACEFUSION, *modelos], cwd=str(config.CARPETA_FACEFUSION))
    if codigo != 0:
        raise RuntimeError(f"FaceFusion terminó con código {codigo}")


def _huggingface(repo, carpeta, patrones):
    from huggingface_hub import snapshot_download

    snapshot_download(repo_id=repo, cache_dir=str(carpeta), allow_patterns=patrones, token=os.getenv("HF_TOKEN") or None)


def stable_diffusion():
    # solo los pesos que usa diffusers (~5,5 GB), no el repositorio completo
    _huggingface(config.SD_MODELO, config.CARPETA_STABLE_DIFFUSION, [
        "model_index.json", "*/*.json", "*/*.txt", "tokenizer/*", "feature_extractor/*",
        "unet/diffusion_pytorch_model.safetensors", "vae/diffusion_pytorch_model.safetensors",
        "text_encoder/model.safetensors", "safety_checker/model.safetensors",
    ])


def svd():
    _huggingface(config.SVD_MODELO, config.CARPETA_SVD, ["model_index.json", "*/*.json", "feature_extractor/*", "*/*.fp16.safetensors"])


def main(argv=None) -> None:
    # ffmpeg.exe vive en .venv\Scripts (FaceFusion lo necesita al descargar)
    os.environ["PATH"] = f"{os.path.dirname(sys.executable)}{os.pathsep}{os.environ.get('PATH', '')}"
    parser = argparse.ArgumentParser(description="Descarga los modelos de la IA local")
    parser.add_argument("ias", nargs="*", choices=IAS, help="por defecto: todas menos svd")
    pedidas = parser.parse_args(argv).ias or [n for n in IAS if n != "svd"]
    print(f"Espacio libre: {shutil.disk_usage(config.RAIZ).free / 1024**3:.1f} GB")
    fallos = []
    for nombre in pedidas:
        print(f"\n=== {nombre} ===")
        try:
            globals()[nombre]()
            print(f"=== {nombre}: listo ===")
        except Exception as error:  # noqa: BLE001
            print(f"=== {nombre}: ERROR {error} ===")
            fallos.append(nombre)
    if fallos:
        sys.exit(f"\nNo se pudieron descargar: {', '.join(fallos)}")
    print("\nModelos listos.")


if __name__ == "__main__":
    main()
