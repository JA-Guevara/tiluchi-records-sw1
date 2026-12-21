"""Mel-Band RoFormer: separa la voz del instrumental (audio-separator)."""

import gc
import os
import shutil
from pathlib import Path
from typing import Dict


class SeparadorRoformer:
    def __init__(self, modelo: str, carpeta_modelos: str):
        self.modelo = modelo
        self.carpeta_modelos = carpeta_modelos

    def separate(self, audio_path: str, output_dir: str) -> Dict[str, str]:
        if not os.path.isfile(audio_path):
            raise FileNotFoundError(f"No existe el audio: {audio_path}")
        os.makedirs(output_dir, exist_ok=True)
        from servidor.medios import preparar_ffmpeg

        preparar_ffmpeg()
        from audio_separator.separator import Separator

        separador = Separator(
            output_dir=output_dir,
            model_file_dir=self.carpeta_modelos,
            output_format="WAV",
        )
        try:
            separador.load_model(model_filename=self.modelo)
            archivos = [
                f if os.path.isabs(f) else os.path.join(output_dir, f)
                for f in separador.separate(audio_path)
            ]
        finally:
            del separador
            gc.collect()

        voz = _elegir_pista(archivos, ("(vocals)", "_vocals", "vocals"), excluir=("instrumental", "no_vocals"))
        resto = [f for f in archivos if f != voz]
        instrumental = _elegir_pista(resto, ("(instrumental)", "_instrumental", "instrumental", "no_vocals")) or (resto[0] if resto else None)
        if not voz or not instrumental:
            raise RuntimeError(f"RoFormer no produjo voz e instrumental: {archivos}")
        vocals_path = os.path.join(output_dir, "vocals.wav")
        instrumental_path = os.path.join(output_dir, "instrumental.wav")
        shutil.move(voz, vocals_path)
        shutil.move(instrumental, instrumental_path)
        return {
            "vocals": vocals_path,
            "instrumental": instrumental_path,
            "provider": "mel_band_roformer",
            "model": self.modelo,
        }

    def release(self) -> None:
        gc.collect()
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass


def _elegir_pista(rutas: list[str], marcas: tuple[str, ...], excluir: tuple[str, ...] = ()) -> str | None:
    for marca in marcas:
        for ruta in rutas:
            nombre = Path(ruta).name.lower()
            if marca in nombre and not any(ex in nombre for ex in excluir):
                return ruta
    return None
