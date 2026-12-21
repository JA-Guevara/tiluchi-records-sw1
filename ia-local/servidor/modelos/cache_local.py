"""Resuelve pesos ya instalados sin iniciar conexiones al registro de modelos."""

import re
from pathlib import Path

from servidor.errores import ModeloNoInstalado


def resolver_snapshot(modelo: str, carpeta: str, obligatorios: tuple[str, ...]) -> str:
    def completo(ruta: Path) -> bool:
        return ruta.is_dir() and all((ruta / nombre).is_file() and (ruta / nombre).stat().st_size > 0 for nombre in obligatorios)

    directa = Path(modelo)
    if completo(directa):
        return str(directa.resolve())
    cache = Path(carpeta)
    if completo(cache):
        return str(cache.resolve())
    repo = cache / ("models--" + modelo.replace("/", "--"))
    snapshots = repo / "snapshots"
    ref = repo / "refs" / "main"
    if ref.is_file():
        revision = ref.read_text(encoding="utf-8").strip()
        if re.fullmatch(r"[0-9a-fA-F]{7,64}", revision) and completo(snapshots / revision):
            return str((snapshots / revision).resolve())
    if snapshots.is_dir():
        candidatos = [ruta for ruta in snapshots.iterdir() if completo(ruta)]
        if len(candidatos) == 1:
            return str(candidatos[0].resolve())
    raise ModeloNoInstalado(f"Modelo {modelo} no instalado completamente. Ejecuta ia-instalar.ps1.")
