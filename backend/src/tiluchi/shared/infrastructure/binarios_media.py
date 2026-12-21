"""Resolucion de herramientas multimedia sin depender del directorio de trabajo."""

import os
import shutil
from pathlib import Path


def resolver_binario(nombre: str, ruta: str | None = None) -> str | None:
    if ruta:
        candidato = Path(ruta).expanduser()
        return str(candidato.resolve()) if candidato.is_file() else shutil.which(ruta)
    en_path = shutil.which(nombre)
    if en_path:
        return en_path
    ejecutable = nombre + (".exe" if os.name == "nt" else "")
    for padre in Path(__file__).resolve().parents:
        for carpeta in ("Scripts", "bin"):
            candidato = padre / "ia-local" / ".venv" / carpeta / ejecutable
            if candidato.is_file():
                return str(candidato)
    return None
