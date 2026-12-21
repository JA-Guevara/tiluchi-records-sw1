"""Utilidad ligera para formatear eventos Server-Sent Events (SSE)."""

import json
from typing import Any


def formatear_evento_sse(evento: str, datos: dict[str, Any]) -> str:
    carga = json.dumps(datos, ensure_ascii=False, default=str)
    return f"event: {evento}\ndata: {carga}\n\n"
