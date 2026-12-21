"""Guarda automática de arquitectura (Screaming, Clean Architecture, SOLID y Vertical Slicing).

Vigila las 8 reglas de AGENTS.md y las 5 guardas adicionales (§8).
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from pydantic import ValidationError as PydanticValidationError

from tiluchi.config.settings import Settings

PACKAGE_ROOT = Path(__file__).resolve().parents[1] / "src" / "tiluchi"

MODULOS_NEGOCIO = {
    "cuentas_acceso",
    "proyectos_estudio",
    "activos_multimedia",
    "orquestacion_procesos",
    "estudio_karaoke",
    "reemplazo_facial",
    "produccion_videoclip",
    "asistente_creativo",
    "administracion",
    "notificaciones",
}

# Features sin HTTP: las ejecuta el worker o se suscriben al bus de eventos.
FEATURES_SOLO_WORKER = {
    ("orquestacion_procesos", "ejecutar_procesos"),
    ("notificaciones", "registrar_avisos"),
    ("notificaciones", "despachar_entregas"),
}

FRAMEWORKS_PROHIBIDOS = {
    "fastapi",
    "starlette",
    "sqlalchemy",
    "alembic",
    "redis",
    "boto3",
    "botocore",
    "httpx",
    "requests",
    "uvicorn",
    "bcrypt",
    "jwt",
    "psycopg",
    "pywebpush",
    "google",
    "cryptography",
    "librosa",
    "soundfile",
    "PIL",
    "numpy",
}

EXTRAS_PROHIBIDOS_EN_DOMINIO = {"pydantic", "pydantic_settings"}


def _importaciones(archivo: Path) -> list[str]:
    arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
    encontradas: list[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            encontradas.extend(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            encontradas.append(nodo.module)
    return encontradas


def _modulo_y_capa(archivo: Path) -> tuple[str, str | None]:
    partes = archivo.relative_to(PACKAGE_ROOT).parts
    modulo = partes[0]
    capa = partes[1] if len(partes) > 2 else None
    return modulo, capa


def test_screaming_architecture_expone_los_diez_modulos_de_negocio() -> None:
    directorios = {
        ruta.name
        for ruta in PACKAGE_ROOT.iterdir()
        if ruta.is_dir() and not ruta.name.startswith("__")
    }
    faltantes = MODULOS_NEGOCIO - directorios
    assert not faltantes, f"Faltan módulos de negocio en src/tiluchi/: {sorted(faltantes)}"


def test_estructura_minima_de_modulos_y_features() -> None:
    errores: list[str] = []
    for mod in sorted(MODULOS_NEGOCIO):
        base = PACKAGE_ROOT / mod
        for requerido in ("api.py", "contenedor.py", "router.py"):
            if not (base / requerido).is_file():
                errores.append(f"Falta {mod}/{requerido}")
        if not (base / "domain").is_dir():
            errores.append(f"Falta carpeta {mod}/domain/")
        features_dir = base / "features"
        if not features_dir.is_dir():
            errores.append(f"Falta carpeta {mod}/features/")
            continue
        for feat in sorted(p for p in features_dir.iterdir() if p.is_dir() and not p.name.startswith("__")):
            if not (feat / "service.py").is_file():
                errores.append(f"Falta {mod}/features/{feat.name}/service.py")
            if (mod, feat.name) in FEATURES_SOLO_WORKER:
                if (feat / "router.py").is_file():
                    errores.append(f"Feature solo-worker {mod}/{feat.name} no debe tener router.py")
            else:
                for arch in ("router.py", "schemas.py"):
                    if not (feat / arch).is_file():
                        errores.append(f"Falta {mod}/features/{feat.name}/{arch}")
    assert not errores, "\n".join(errores)


def test_regla5_domain_es_python_puro_sin_frameworks_ni_capas_externas() -> None:
    violaciones: list[str] = []
    prohibidos = FRAMEWORKS_PROHIBIDOS | EXTRAS_PROHIBIDOS_EN_DOMINIO

    for archivo in PACKAGE_ROOT.rglob("*.py"):
        _, capa = _modulo_y_capa(archivo)
        if capa != "domain":
            continue
        for modulo in _importaciones(archivo):
            raiz = modulo.split(".")[0]
            if raiz in prohibidos:
                violaciones.append(
                    f"{archivo.relative_to(PACKAGE_ROOT)} importa framework '{modulo}'"
                )
            partes = modulo.split(".")
            if partes[0] == "tiluchi" and len(partes) >= 3:
                if partes[1] == "config" or partes[2] in {
                    "features",
                    "infrastructure",
                    "presentation",
                }:
                    violaciones.append(
                        f"{archivo.relative_to(PACKAGE_ROOT)} viola Regla de Dependencia -> '{modulo}'"
                    )

    assert not violaciones, "\n".join(violaciones)


def test_regla2_services_de_features_no_importan_frameworks_directamente() -> None:
    violaciones: list[str] = []

    for archivo in PACKAGE_ROOT.rglob("service.py"):
        _, capa = _modulo_y_capa(archivo)
        if capa != "features":
            continue
        for modulo in _importaciones(archivo):
            raiz = modulo.split(".")[0]
            if raiz in FRAMEWORKS_PROHIBIDOS:
                violaciones.append(
                    f"{archivo.relative_to(PACKAGE_ROOT)} acopla framework '{modulo}'"
                )

    assert not violaciones, "\n".join(violaciones)


def test_regla3_independencia_entre_features_del_mismo_modulo() -> None:
    violaciones: list[str] = []

    for mod in sorted(MODULOS_NEGOCIO):
        features_dir = PACKAGE_ROOT / mod / "features"
        if not features_dir.is_dir():
            continue
        for archivo in features_dir.rglob("*.py"):
            partes_rel = archivo.relative_to(features_dir).parts
            if len(partes_rel) < 2:
                continue
            feature_actual = partes_rel[0]
            for imp in _importaciones(archivo):
                partes = imp.split(".")
                if (
                    len(partes) >= 4
                    and partes[0] == "tiluchi"
                    and partes[1] == mod
                    and partes[2] == "features"
                    and partes[3] != feature_actual
                ):
                    violaciones.append(
                        f"{archivo.relative_to(PACKAGE_ROOT)} importa feature hermano '{imp}'"
                    )

    assert not violaciones, "\n".join(violaciones)


def test_regla1_routers_solo_importan_su_service_schemas_contenedor_y_shared_presentation() -> None:
    violaciones: list[str] = []

    for mod in sorted(MODULOS_NEGOCIO):
        features_dir = PACKAGE_ROOT / mod / "features"
        if not features_dir.is_dir():
            continue
        for archivo in features_dir.rglob("router.py"):
            partes_rel = archivo.relative_to(features_dir).parts
            feature = partes_rel[0]
            permitidos_tiluchi = {
                f"tiluchi.{mod}.contenedor",
                f"tiluchi.{mod}.features.{feature}.schemas",
                f"tiluchi.{mod}.features.{feature}.service",
            }
            for imp in _importaciones(archivo):
                if not imp.startswith("tiluchi."):
                    continue
                if imp in permitidos_tiluchi or imp.startswith("tiluchi.shared.presentation"):
                    continue
                violaciones.append(
                    f"{archivo.relative_to(PACKAGE_ROOT)} importa fuera de lista permitida: '{imp}'"
                )

    assert not violaciones, "\n".join(violaciones)


def test_regla4_un_modulo_solo_importa_api_de_otro_modulo_y_api_no_expone_orm() -> None:
    violaciones: list[str] = []

    for archivo in PACKAGE_ROOT.rglob("*.py"):
        modulo_actual, _ = _modulo_y_capa(archivo)
        if modulo_actual not in MODULOS_NEGOCIO:
            continue
        imports = _importaciones(archivo)
        for modulo in imports:
            partes = modulo.split(".")
            if (
                len(partes) >= 3
                and partes[0] == "tiluchi"
                and partes[1] in MODULOS_NEGOCIO
                and partes[1] != modulo_actual
                and partes[2] != "api"
            ):
                violaciones.append(
                    f"Módulo '{modulo_actual}' ({archivo.relative_to(PACKAGE_ROOT)}) "
                    f"importa interno '{modulo}' en lugar de 'tiluchi.{partes[1]}.api'"
                )
        if archivo.name == "api.py":
            for modulo in imports:
                if ".infrastructure" in modulo or modulo.split(".")[0] in FRAMEWORKS_PROHIBIDOS:
                    violaciones.append(
                        f"{archivo.relative_to(PACKAGE_ROOT)} importa infraestructura/ORM '{modulo}'"
                    )

    assert not violaciones, "\n".join(violaciones)


def test_regla8_ningun_modulo_de_negocio_importa_config_salvo_contenedor() -> None:
    violaciones: list[str] = []

    for mod in sorted(MODULOS_NEGOCIO):
        for archivo in (PACKAGE_ROOT / mod).rglob("*.py"):
            if archivo.name == "contenedor.py":
                continue
            for imp in _importaciones(archivo):
                if imp == "tiluchi.config" or imp.startswith("tiluchi.config."):
                    violaciones.append(
                        f"{archivo.relative_to(PACKAGE_ROOT)} importa '{imp}' fuera de contenedor.py"
                    )

    assert not violaciones, "\n".join(violaciones)


def test_rnf05_settings_falla_sin_secreto_valido_y_rechaza_cors_comodin() -> None:
    with pytest.raises(PydanticValidationError):
        Settings(_env_file=None, JWT_SECRET="corto")  # type: ignore[call-arg]

    with pytest.raises(PydanticValidationError):
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            JWT_SECRET="secreto-de-prueba-con-mas-de-32-caracteres-seguros",
            CORS_ORIGINS="*",
        )
