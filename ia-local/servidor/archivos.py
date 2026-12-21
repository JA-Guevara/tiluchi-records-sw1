"""Carpeta temporal por petición: entrada recibida y archivos generados (se borran solos)."""

import re
import shutil
import time
import uuid
from pathlib import Path

from servidor import config

_EXTENSION_VALIDA = re.compile(r"^\.[a-z0-9]{1,8}$")


def sanitizar_extension(nombre: str, defecto: str = ".bin") -> str:
    ext = Path(nombre or "").suffix.lower()
    return ext if _EXTENSION_VALIDA.match(ext) else defecto


def nueva_carpeta() -> tuple[str, Path]:
    limpiar_antiguos()
    identificador = uuid.uuid4().hex
    carpeta = config.CARPETA_RESULTADOS / identificador
    (carpeta / "entrada").mkdir(parents=True)
    return identificador, carpeta


def url(identificador: str, nombre: str) -> str:
    return f"/resultados/{identificador}/{nombre}"


def guardar_subida(subida, carpeta: Path, nombre_base: str) -> Path:
    extension = sanitizar_extension(subida.filename or "")
    destino = carpeta / "entrada" / f"{nombre_base}{extension}"
    try:
        with destino.open("wb") as archivo:
            shutil.copyfileobj(subida.file, archivo)
    finally:
        cerrar = getattr(subida.file, "close", None)
        if callable(cerrar):
            cerrar()
    return destino


def borrar_entrada(carpeta: Path) -> None:
    shutil.rmtree(carpeta / "entrada", ignore_errors=True)


def limpiar_antiguos() -> None:
    raiz = config.CARPETA_RESULTADOS
    if not raiz.is_dir():
        return
    limite = time.time() - config.HORAS_RESULTADOS * 3600
    for carpeta in raiz.iterdir():
        if carpeta.is_dir() and carpeta.stat().st_mtime < limite:
            shutil.rmtree(carpeta, ignore_errors=True)
