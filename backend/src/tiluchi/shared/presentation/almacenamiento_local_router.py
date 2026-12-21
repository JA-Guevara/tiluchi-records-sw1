"""Endpoints HTTP técnicos de transferencia local (solo activos con STORAGE_BACKEND=local)."""

from __future__ import annotations

from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse, Response

from tiluchi.shared.domain.errores import ValidationError
from tiluchi.shared.infrastructure.almacenamiento.local import AlmacenamientoLocal


def crear_router_almacenamiento_local(almacenamiento: AlmacenamientoLocal) -> APIRouter:
    router = APIRouter(prefix="/almacenamiento", tags=["Almacenamiento Local"])

    @router.put("/subir", status_code=200)
    async def subir_objeto(
        request: Request,
        clave: str = Query(...),
        mime: str = Query("application/octet-stream"),
        expira: int = Query(...),
        firma: str = Query(...),
        max_bytes: int | None = Query(None),
    ) -> Response:
        almacenamiento.verificar_firma("upload", clave, expira, firma)
        contenido = await request.body()
        if max_bytes is not None and len(contenido) > max_bytes:
            raise ValidationError(
                f"El archivo supera el tamaño máximo permitido ({max_bytes} bytes).",
                code="FILE_TOO_LARGE",
            )
        almacenamiento.guardar_bytes(clave, contenido, mime)
        return Response(status_code=200)

    @router.get("/descargar")
    def descargar_objeto(
        clave: str = Query(...),
        nombre: str = Query("archivo"),
        disposicion: str = Query("attachment"),
        expira: int = Query(...),
        firma: str = Query(...),
    ) -> FileResponse:
        almacenamiento.verificar_firma("download", clave, expira, firma)
        ruta = almacenamiento.ruta_fisica(clave)
        tipo_disp = "inline" if disposicion == "inline" else "attachment"
        return FileResponse(
            path=ruta,
            filename=nombre,
            content_disposition_type=tipo_disp,
        )

    return router
