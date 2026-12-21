"""CLI operativo para crear o promover un usuario administrador sin tocar SQL manualmente.

Uso (desde backend/):
    .\\.venv\\Scripts\\python.exe scripts/crear_admin.py --correo admin@tiluchi.com --contrasena "..." --nombre "Admin"
    .\\.venv\\Scripts\\python.exe scripts/crear_admin.py --promover usuario@tiluchi.com
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tiluchi.config.contenedor import inicializar_contenedor  # noqa: E402
from tiluchi.cuentas_acceso import api as cuentas_api  # noqa: E402
from tiluchi.cuentas_acceso.contenedor import (  # noqa: E402
    obtener_estado,
    servicio_registrar_usuario,
)
from tiluchi.shared.domain.enums import UserRole  # noqa: E402
from tiluchi.shared.domain.errores import DomainError  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--correo", help="Correo del nuevo administrador")
    parser.add_argument("--contrasena", help="Contraseña (si se omite se solicita sin eco)")
    parser.add_argument("--nombre", default="Administrador", help="Nombre visible")
    parser.add_argument("--promover", help="Promueve un correo ya registrado al rol ADMIN")
    args = parser.parse_args()

    if not args.promover and not args.correo:
        parser.error("Indica --correo para crear uno nuevo o --promover para ascender uno existente.")

    inicializar_contenedor(crear_tablas=True)
    estado = obtener_estado()

    try:
        if args.promover:
            correo_norm = args.promover.strip().lower()
            usuario = estado.usuarios.buscar_por_correo(correo_norm)
            if usuario is None:
                print(f"No existe ningún usuario con el correo '{correo_norm}'.", file=sys.stderr)
                return 1
            dto = cuentas_api.cambiar_rol_usuario(usuario.id, UserRole.ADMIN)
            print(f"Usuario '{dto.correo}' promovido a {dto.rol.value} (id={dto.id}).")
            return 0

        correo_norm = str(args.correo).strip().lower()
        existente = estado.usuarios.buscar_por_correo(correo_norm)
        if existente is not None:
            dto = cuentas_api.cambiar_rol_usuario(existente.id, UserRole.ADMIN)
            print(f"El correo '{dto.correo}' ya existía; rol actualizado a {dto.rol.value}.")
            return 0

        contrasena = args.contrasena or getpass.getpass("Contraseña del administrador: ")
        res = servicio_registrar_usuario().ejecutar(
            correo=correo_norm,
            contrasena=contrasena,
            nombre=args.nombre,
        )
        dto = cuentas_api.cambiar_rol_usuario(res.usuario.id, UserRole.ADMIN)
        print(f"Administrador creado: {dto.correo} (rol={dto.rol.value}, id={dto.id}).")
        return 0
    except DomainError as exc:
        print(f"Error [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
