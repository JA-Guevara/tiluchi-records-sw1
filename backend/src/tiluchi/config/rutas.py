"""Registro central de routers de los 10 módulos bajo /api/v1 y endpoint /salud."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, FastAPI

from tiluchi.activos_multimedia.router import router as activos_router
from tiluchi.administracion.router import router as admin_router
from tiluchi.asistente_creativo.router import router as asistente_router
from tiluchi.config.contenedor import ContenedorGlobal
from tiluchi.cuentas_acceso.router import router as cuentas_router
from tiluchi.estudio_karaoke.router import router as karaoke_router
from tiluchi.notificaciones import api as notificaciones_api
from tiluchi.notificaciones.router import router as notificaciones_router
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.orquestacion_procesos.router import router as procesos_router
from tiluchi.produccion_videoclip.router import router as videoclip_router
from tiluchi.proyectos_estudio.router import router as proyectos_router
from tiluchi.reemplazo_facial.router import router as facial_router
from tiluchi.shared.presentation.almacenamiento_local_router import (
    crear_router_almacenamiento_local,
)


def montar_rutas(app: FastAPI, contenedor: ContenedorGlobal) -> None:
    @app.get("/salud", tags=["Salud"])
    def salud_raiz() -> dict[str, Any]:
        cola = procesos_api.resumen_cola()
        return {
            "estado": "ok",
            "servicio": "tiluchi-backend",
            "entorno": contenedor.settings.APP_ENV,
            "almacenamiento": contenedor.settings.STORAGE_BACKEND,
            "cola_pendientes": cola.pendientes,
            "gpu_ocupada": cola.gpu_ocupada,
            "ia": {
                **contenedor.cadena_llm.estado(),
                "servidor_modelos_disponible": cola.ia_local_disponible,
                "svd_habilitado": contenedor.settings.IA_SVD_HABILITADO,
                "respaldo_separacion": contenedor.settings.IA_SEPARACION_RESPALDO,
            },
            "push": notificaciones_api.estado_canales(),
        }

    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(cuentas_router)
    api_v1.include_router(proyectos_router)
    api_v1.include_router(activos_router)
    api_v1.include_router(procesos_router)
    api_v1.include_router(karaoke_router)
    api_v1.include_router(facial_router)
    api_v1.include_router(videoclip_router)
    api_v1.include_router(asistente_router)
    api_v1.include_router(admin_router)
    api_v1.include_router(notificaciones_router)

    if contenedor.almacenamiento_local is not None:
        api_v1.include_router(
            crear_router_almacenamiento_local(contenedor.almacenamiento_local)
        )

    app.include_router(api_v1)
