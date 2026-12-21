from typing import Literal

from pydantic import BaseModel

FormatoSubtitulo = Literal["lrc", "srt", "ass"]


class ExportarSubtitulosSalida(BaseModel):
    proceso_id: str
    formato: FormatoSubtitulo
    nombre_archivo: str
    contenido: str
