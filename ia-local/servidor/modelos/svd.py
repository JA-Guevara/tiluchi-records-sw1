"""Stable Video Diffusion XT: imagen -> cuadros de video. Recibe parámetros técnicos del modelo."""

import gc
import os
import random
from typing import Dict, List, Optional, Tuple

from PIL import Image


class StableVideoDiffusion:
    def __init__(self, modelo: str, carpeta: str):
        self.modelo = modelo
        self.carpeta = carpeta
        self._pipeline = None

    def animar(
        self,
        imagen: str,
        cuadros: int = 14,
        motion_bucket_id: int = 127,
        fps: int = 7,
        pasos: int = 25,
        ancho: int = 768,
        alto: int = 432,
        semilla: Optional[int] = None,
        decode_chunk_size: int = 2,
    ) -> Tuple[List[Image.Image], Dict]:
        pipeline, torch = self._cargar()
        semilla = semilla if semilla is not None else random.randint(0, 2**31 - 1)
        entrada = Image.open(imagen).convert("RGB").resize((_multiplo(ancho), _multiplo(alto)), Image.Resampling.LANCZOS)
        cuadros_reales = max(2, min(int(cuadros), 25))
        motion_real = max(1, min(int(motion_bucket_id), 255))
        fps_real = max(1, min(int(fps), 30))
        pasos_reales = max(1, min(int(pasos), 50))
        resultado = pipeline(
            entrada,
            width=entrada.width,
            height=entrada.height,
            num_frames=cuadros_reales,
            motion_bucket_id=motion_real,
            fps=fps_real,
            num_inference_steps=pasos_reales,
            decode_chunk_size=max(1, int(decode_chunk_size)),
            noise_aug_strength=0.02,
            generator=torch.Generator(device="cpu").manual_seed(semilla),
        )
        lista = [cuadro.convert("RGB") for cuadro in resultado.frames[0]]
        if not lista:
            raise RuntimeError("SVD no devolvió cuadros")
        return lista, {
            "semilla": semilla,
            "cuadros": len(lista),
            "fps": fps_real,
            "motion_bucket_id": motion_real,
            "ancho": entrada.width,
            "alto": entrada.height,
        }

    def _cargar(self):
        import torch

        if self._pipeline is None:
            from diffusers import StableVideoDiffusionPipeline
            from servidor.modelos.cache_local import resolver_snapshot

            ruta = resolver_snapshot(self.modelo, self.carpeta, ("model_index.json",))
            cuda = torch.cuda.is_available()
            os.makedirs(self.carpeta, exist_ok=True)
            opciones = {"cache_dir": self.carpeta, "torch_dtype": torch.float16 if cuda else torch.float32}
            if cuda:
                opciones["variant"] = "fp16"
            pipeline = StableVideoDiffusionPipeline.from_pretrained(ruta, local_files_only=True, **opciones)
            pipeline.set_progress_bar_config(disable=True)
            pipeline.unet.enable_forward_chunking()
            if cuda:
                pipeline.enable_model_cpu_offload()
            self._pipeline = pipeline
        return self._pipeline, torch

    def release(self) -> None:
        self._pipeline = None
        gc.collect()
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass


def _multiplo(valor: int, base: int = 64) -> int:
    return max(base, int(valor) // base * base)
