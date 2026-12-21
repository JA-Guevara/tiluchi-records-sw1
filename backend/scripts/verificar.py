"""Suite reproducible de validacion; no modifica .env ni migra la BD de la aplicacion."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

RAIZ = Path(__file__).resolve().parents[1]


class ExigirTodas:
    """Los skips no representan verificaciones aprobadas en una ejecución estricta."""

    def __init__(self) -> None:
        self.omitidas = 0

    def pytest_runtest_logreport(self, report) -> None:
        if report.skipped:
            self.omitidas += 1

    def pytest_sessionfinish(self, session, exitstatus) -> None:
        if self.omitidas and exitstatus == pytest.ExitCode.OK:
            print(f"VERIFICACION INCOMPLETA: {self.omitidas} pruebas omitidas.", flush=True)
            session.exitstatus = pytest.ExitCode.TESTS_FAILED


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verificar TiluchiRecords con pruebas locales y, opcionalmente, reales."
    )
    parser.add_argument(
        "--reales", action="store_true", help="PostgreSQL de prueba y motores multimedia reales"
    )
    parser.add_argument(
        "--gemini", action="store_true", help="Probar chat y guion reales con Gemini, sin Ollama"
    )
    parser.add_argument("--ollama", action="store_true", help="Probar chat Ollama real")
    alcance = parser.add_mutually_exclusive_group()
    alcance.add_argument(
        "--solo-externas", action="store_true", help="Omitir pruebas unitarias y HTTP falsas"
    )
    alcance.add_argument(
        "--solo-locales", action="store_true", help="Omitir las pruebas de servicios externos"
    )
    parser.add_argument(
        "--exigir-todas", action="store_true", help="Salir con error si hay pruebas omitidas"
    )
    parser.add_argument("--audio", type=Path, help="Audio de prueba autorizado")
    parser.add_argument("--video", type=Path, help="Video de prueba autorizado para FaceFusion")
    parser.add_argument("--foto", type=Path, help="Foto de prueba autorizada para FaceFusion")
    args = parser.parse_args()
    os.chdir(RAIZ)
    datos = dotenv_values(RAIZ / ".env")

    def valor(nombre: str) -> str | None:
        return os.getenv(nombre) or datos.get(nombre)

    if args.reales:
        os.environ["TILUCHI_TEST_IA"] = "1"
        os.environ["TILUCHI_TEST_IA_INFERENCIA"] = "1"
        url_test = valor("TILUCHI_TEST_POSTGRES_URL")
        url_app = valor("DATABASE_URL")
        if not url_test and url_app:
            app = make_url(url_app)
            if app.get_backend_name() == "postgresql" and app.database == "tiluchi":
                url_test = app.set(database="tiluchi_test").render_as_string(hide_password=False)
        if not url_test:
            parser.error(
                "Configurar TILUCHI_TEST_POSTGRES_URL con una base dedicada y vacia terminada en _test"
            )
        destino = make_url(url_test)
        if destino.get_backend_name() != "postgresql" or not (destino.database or "").endswith(
            "_test"
        ):
            parser.error("La base de prueba debe ser PostgreSQL y terminar en _test")
        if url_app:
            app = make_url(url_app)
            if (destino.host, destino.port or 5432, destino.database) == (
                app.host,
                app.port or 5432,
                app.database,
            ):
                parser.error("No se permite probar con la base de la aplicacion")
        os.environ["TILUCHI_TEST_POSTGRES_URL"] = url_test
    else:
        os.environ["TILUCHI_TEST_IA"] = "0"
        os.environ["TILUCHI_TEST_IA_INFERENCIA"] = "0"
        os.environ["TILUCHI_TEST_POSTGRES_URL"] = ""
    os.environ["TILUCHI_TEST_GEMINI"] = "1" if args.gemini else "0"
    os.environ["TILUCHI_TEST_OLLAMA"] = "1" if args.ollama else "0"
    if args.gemini and not (valor("AI_API_KEY") or valor("GEMINI_API_KEY")):
        parser.error("Configurar AI_API_KEY para probar Gemini")
    for nombre, archivo in (("AUDIO", args.audio), ("VIDEO", args.video), ("FOTO", args.foto)):
        if archivo:
            if not archivo.is_file():
                parser.error(f"El archivo {nombre} no existe")
            os.environ[f"TILUCHI_TEST_{nombre}"] = str(archivo.resolve())
    print(
        "Pruebas reales de multimedia:",
        args.reales,
        "| Gemini:",
        args.gemini,
        "| Ollama:",
        args.ollama,
        flush=True,
    )
    if args.reales:
        print(
            "PostgreSQL de prueba separado. FaceFusion usa material sintetico si no se indican archivos propios.",
            flush=True,
        )
    pytest_args = ["-ra", "-q", "--tb=short"]
    if args.solo_externas:
        pytest_args.extend(["-m", "postgres or ia_local or gemini or ollama"])
    if args.solo_locales:
        pytest_args.extend(["-m", "not (postgres or ia_local or gemini or ollama)"])
    return pytest.main(pytest_args, plugins=[ExigirTodas()] if args.exigir_todas else [])


if __name__ == "__main__":
    raise SystemExit(main())
