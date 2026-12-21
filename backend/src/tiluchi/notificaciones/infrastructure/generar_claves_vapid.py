"""Genera las claves VAPID de Web Push y las escribe en el .env sin mostrarlas.

Uso (desde backend/):  python -m tiluchi.notificaciones.infrastructure.generar_claves_vapid
Si el .env ya tiene claves, no las cambia (cambiarlas invalida las suscripciones existentes),
salvo que se pase --reemplazar.
"""

from __future__ import annotations

import argparse
import base64
import re
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def _b64url(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def nuevas_claves() -> tuple[str, str]:
    privada = ec.generate_private_key(ec.SECP256R1())
    bruta_privada = privada.private_numbers().private_value.to_bytes(32, "big")
    bruta_publica = privada.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    return _b64url(bruta_privada), _b64url(bruta_publica)


def _poner(texto: str, nombre: str, valor: str) -> str:
    patron = re.compile(rf"^{nombre}=.*$", re.MULTILINE)
    if patron.search(texto):
        return patron.sub(f"{nombre}={valor}", texto, count=1)
    return texto.rstrip("\r\n") + f"\n{nombre}={valor}\n"


def _valor(texto: str, nombre: str) -> str:
    m = re.search(rf"^{nombre}=(.*)$", texto, re.MULTILINE)
    return m.group(1).strip() if m else ""


def escribir_en_env(ruta: Path, reemplazar: bool = False) -> bool:
    texto = ruta.read_text(encoding="utf-8") if ruta.exists() else ""
    if _valor(texto, "VAPID_PRIVATE_KEY") and _valor(texto, "VAPID_PUBLIC_KEY") and not reemplazar:
        return False
    privada, publica = nuevas_claves()
    texto = _poner(texto, "VAPID_PUBLIC_KEY", publica)
    texto = _poner(texto, "VAPID_PRIVATE_KEY", privada)
    ruta.write_text(texto, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", default=".env", help="Ruta del archivo .env (por defecto ./.env)")
    parser.add_argument("--reemplazar", action="store_true", help="Generar claves nuevas aunque ya existan")
    args = parser.parse_args()
    ruta = Path(args.env)
    if escribir_en_env(ruta, args.reemplazar):
        print(f"Claves VAPID nuevas escritas en {ruta} (no se muestran por seguridad).")
    else:
        print(f"{ruta} ya tiene claves VAPID; no se cambiaron. Usa --reemplazar para generarlas de nuevo.")


if __name__ == "__main__":
    main()
