"""Endpoints HTTP técnicos de transferencia local (solo activos con STORAGE_BACKEND=local)."""

from __future__ import annotations

import asyncio
import os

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
        del mime  # reservado en la firma de la URL prefirmada
        almacenamiento.verificar_firma("upload", clave, expira, firma)

        # Rechazar antes de leer el cuerpo si el encabezado ya excede el máximo.
        cl_header = request.headers.get("content-length")
        if max_bytes is not None and cl_header and cl_header.isdigit():
            if int(cl_header) > max_bytes:
                raise ValidationError(
                    f"El archivo supera el tamaño máximo permitido ({max_bytes} bytes).",
                    code="FILE_TOO_LARGE",
                )

        # Streaming directo a disco en chunks: consumo constante de RAM (<1 MB) incluso con vídeos grandes.
        temporal, destino = almacenamiento.preparar_escritura_temporal(clave)
        total = 0
        try:
            with temporal.open("wb") as salida:
                async for chunk in request.stream():
                    if not chunk:
                        continue
                    total += len(chunk)
                    if max_bytes is not None and total > max_bytes:
                        raise ValidationError(
                            f"El archivo supera el tamaño máximo permitido ({max_bytes} bytes).",
                            code="FILE_TOO_LARGE",
                        )
                    await asyncio.to_thread(salida.write, chunk)
            await asyncio.to_thread(os.replace, temporal, destino)
        except BaseException:
            temporal.unlink(missing_ok=True)
            raise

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
