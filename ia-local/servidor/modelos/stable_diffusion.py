"""Stable Diffusion 1.5: texto -> imagen. Todos los valores llegan en la petición; no hay prompts fijos."""

import gc
import os
import random
from typing import Dict, Optional


class StableDiffusion:
    def __init__(self, modelo: str, carpeta: str, offload_cpu: bool = True):
        self.modelo = modelo
        self.carpeta = carpeta
        self.offload_cpu = offload_cpu
        self._pipeline = None

    def generar(
        self,
        prompt: str,
        salida: str,
        negative_prompt: Optional[str] = None,
        ancho: int = 512,
        alto: int = 512,
        pasos: int = 25,
        guia: float = 7.5,
        semilla: Optional[int] = None,
    ) -> Dict:
        pipeline, torch = self._cargar()
        semilla = semilla if semilla is not None else random.randint(0, 2**31 - 1)
        pasos_reales = max(1, min(int(pasos), 100))
        imagen = pipeline(
            prompt=prompt,
            negative_prompt=negative_prompt or None,
            width=_dimension(ancho),
            height=_dimension(alto),
            num_inference_steps=pasos_reales,
            guidance_scale=float(guia),
            generator=torch.Generator(device="cpu").manual_seed(semilla),
        ).images[0]
        imagen.save(salida)
        return {"semilla": semilla, "ancho": imagen.width, "alto": imagen.height, "pasos": pasos_reales}

    def _cargar(self):
        import torch

        if self._pipeline is None:
            from diffusers import DPMSolverMultistepScheduler, StableDiffusionPipeline
            from servidor.modelos.cache_local import resolver_snapshot

            ruta = resolver_snapshot(self.modelo, self.carpeta, ("model_index.json",))
            cuda = torch.cuda.is_available()
            os.makedirs(self.carpeta, exist_ok=True)
            pipeline = StableDiffusionPipeline.from_pretrained(
                ruta, local_files_only=True, cache_dir=self.carpeta, torch_dtype=torch.float16 if cuda else torch.float32, use_safetensors=True,
            )
            pipeline.scheduler = DPMSolverMultistepScheduler.from_config(
                pipeline.scheduler.config, use_karras_sigmas=True
            )
            pipeline.set_progress_bar_config(disable=True)
            pipeline.enable_attention_slicing()
            pipeline.vae.enable_slicing()
            if cuda and self.offload_cpu:
                pipeline.enable_model_cpu_offload()  # necesario con 4 GB de VRAM
            else:
                pipeline = pipeline.to("cuda" if cuda else "cpu")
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


def _dimension(valor: int) -> int:
    return max(256, min(1024, int(valor) // 8 * 8))
