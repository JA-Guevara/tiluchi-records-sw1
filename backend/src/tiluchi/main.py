"""Punto de entrada FastAPI de TiluchiRecords (create_app factory)."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from tiluchi.config.contenedor import inicializar_contenedor
from tiluchi.config.rutas import montar_rutas
from tiluchi.config.settings import Settings, obtener_settings
from tiluchi.shared.presentation.errores_http import registrar_manejadores_error


def create_app(
    settings: Settings | None = None,
    *,
    crear_tablas: bool | None = None,
    **sobrescrituras: Any,
) -> FastAPI:
    cfg = settings or obtener_settings()
    contenedor = inicializar_contenedor(
        cfg,
        crear_tablas=(cfg.APP_ENV != "production" if crear_tablas is None else crear_tablas),
        **sobrescrituras,
    )

    app = FastAPI(
        title="TiluchiRecords API",
        version="1.0.0",
        description=(
            "Backend de TiluchiRecords — Screaming Architecture, Vertical Slicing, "
            "Clean Architecture y SOLID sobre FastAPI."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.origenes_cors,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    registrar_manejadores_error(app)
    montar_rutas(app, contenedor)
    app.state.contenedor = contenedor
    return app
