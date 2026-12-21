"""Envoltorio tecnico del CLI: conserva el rechazo del analizador sin modificar el proveedor."""
import os
import sys
from pathlib import Path


def main():
    # Directorio del proveedor establecido por subprocess; no se cambia su codigo.
    sys.path.insert(0, str(Path.cwd()))
    os.environ["OMP_NUM_THREADS"] = "1"
    from facefusion import conda, core

    original = core.conditional_process

    def conservar_codigo():
        codigo = original()
        if codigo == 3:
            print("MODELO_CONTENIDO_RECHAZADO", flush=True)
        return codigo

    core.conditional_process = conservar_codigo
    conda.setup()
    core.cli()


if __name__ == "__main__":
    main()
