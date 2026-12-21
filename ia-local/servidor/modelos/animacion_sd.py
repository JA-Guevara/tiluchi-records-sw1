"""Animación con IA usando Stable Diffusion 1.5 Img2Img + interpolación fluida (cabe en 4 GB VRAM)."""

from __future__ import annotations

import gc
import math
import os
import random
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image


def interpolar_cuadros(clave_a: Image.Image, clave_b: Image.Image, pasos: int) -> List[Image.Image]:
    """Interpola suavemente (ease-in-out) entre dos cuadros clave del mismo tamaño."""
    a = np.asarray(clave_a, dtype=np.float32)
    b = np.asarray(clave_b, dtype=np.float32)
    cuadros: List[Image.Image] = []
    total = max(1, int(pasos))
    for i in range(total):
        t = i / total
        suave = 0.5 - 0.5 * math.cos(math.pi * t)
        mezcla = np.clip((1.0 - suave) * a + suave * b, 0, 255).astype(np.uint8)
        cuadros.append(Image.fromarray(mezcla))
    return cuadros


def _deriva_suave(imagen: Image.Image, paso: int, zoom: float = 1.04) -> Image.Image:
    """Aplica un ligero desplazamiento/zoom antes de img2img para reforzar la sensación de cámara viva."""
    ancho, alto = imagen.size
    recorte_w = max(8, int(round(ancho / zoom)))
    recorte_h = max(8, int(round(alto / zoom)))
    sobrante_x = max(0, ancho - recorte_w)
    sobrante_y = max(0, alto - recorte_h)
    frac = ((paso % 3) / 2.0) if sobrante_x else 0.5
    x0 = int(round(sobrante_x * frac))
    y0 = int(round(sobrante_y * (0.35 if paso % 2 == 0 else 0.65)))
    recorte = imagen.crop((x0, y0, x0 + recorte_w, y0 + recorte_h))
    return recorte.resize((ancho, alto), Image.Resampling.LANCZOS)


class AnimadorDifusionLocal:
    """Genera secuencias animadas evolucionando la escena con SD 1.5 Img2Img sobre el disco local."""

    def __init__(self, modelo: str, carpeta: str):
        self.modelo = modelo
        self.carpeta = carpeta
        self._pipeline = None

    def animar(
        self,
        imagen: str,
        cuadros: int = 24,
        motion_bucket_id: int = 127,
        fps: int = 12,
        pasos: int = 12,
        ancho: int = 512,
        alto: int = 288,
        semilla: Optional[int] = None,
        prompt: Optional[str] = None,
        intensidad: float = 0.34,
    ) -> Tuple[List[Image.Image], Dict]:
        pipeline, torch = self._cargar()
        semilla_base = semilla if semilla is not None else random.randint(0, 2**31 - 1)
        w, h = _ajustar_dimension(ancho, alto)
        base = Image.open(imagen).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)

        claves = [base]
        actual = base
        pasos_reales = max(8, min(int(pasos), 25))
        fuerza = max(0.20, min(float(intensidad), 0.55))
        guia_texto = (
            (prompt or "").strip()
            or "dynamic atmospheric lighting, subtle motion, glowing atmosphere, flowing camera drift, cinematic"
        )
        # Reutilizamos 3 cuadros clave en img2img: rápido (~5 s en 4 GB) y sin romper VRAM.
        for idx in range(3):
            entrada_paso = _deriva_suave(actual, idx)
            actual = pipeline(
                prompt=f"{guia_texto}, dynamic volumetric light, living motion, coherent scene",
                negative_prompt="blurry, static, deformed face, artifacts, text, watermark, distorted",
                image=entrada_paso,
                strength=fuerza,
                num_inference_steps=pasos_reales,
                guidance_scale=7.0,
                generator=torch.Generator(device="cpu").manual_seed(semilla_base + idx + 1),
            ).images[0]
            claves.append(actual)

        fps_real = max(6, min(int(fps), 24))
        total_deseado = max(12, min(int(cuadros), 48))
        pasos_por_tramo = max(3, round(total_deseado / max(1, len(claves))))
        secuencia: List[Image.Image] = []
        ciclo = [*claves, claves[0]]
        for idx in range(len(ciclo) - 1):
            secuencia.extend(interpolar_cuadros(ciclo[idx], ciclo[idx + 1], pasos_por_tramo))

        return secuencia, {
            "semilla": semilla_base,
            "cuadros": len(secuencia),
            "fps": fps_real,
            "motion_bucket_id": max(1, min(int(motion_bucket_id), 255)),
            "ancho": w,
            "alto": h,
            "motor": "sd_img2img",
        }

    def _cargar(self):
        import torch

        if self._pipeline is None:
            from diffusers import DPMSolverMultistepScheduler, StableDiffusionImg2ImgPipeline
            from servidor.modelos.cache_local import resolver_snapshot

            ruta = resolver_snapshot(self.modelo, self.carpeta, ("model_index.json",))
            cuda = torch.cuda.is_available()
            os.makedirs(self.carpeta, exist_ok=True)
            pipeline = StableDiffusionImg2ImgPipeline.from_pretrained(
                ruta,
                local_files_only=True,
                cache_dir=self.carpeta,
                torch_dtype=torch.float16 if cuda else torch.float32,
                use_safetensors=True,
            )
            pipeline.scheduler = DPMSolverMultistepScheduler.from_config(
                pipeline.scheduler.config, use_karras_sigmas=True
            )
            pipeline.set_progress_bar_config(disable=True)
            pipeline.enable_attention_slicing()
            pipeline.vae.enable_slicing()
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


def _ajustar_dimension(ancho: int, alto: int) -> Tuple[int, int]:
    """Escala proporcionalmente manteniendo el lado mayor en 512 px para inferencia rápida."""
    a = max(256, int(ancho))
    b = max(256, int(alto))
    mayor = max(a, b)
    escala = min(1.0, 512.0 / mayor)
    w = max(256, int(a * escala) // 8 * 8)
    h = max(256, int(b * escala) // 8 * 8)
    return w, h
