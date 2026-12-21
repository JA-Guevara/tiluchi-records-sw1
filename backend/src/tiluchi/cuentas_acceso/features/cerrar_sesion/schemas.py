from pydantic import BaseModel


class CierreSesionSalida(BaseModel):
    mensaje: str
    sesiones_revocadas: int
