from pydantic import BaseModel


class RevocarConsentimientoSalida(BaseModel):
    consentimiento_id: str
    activos_eliminados: int
    mensaje: str
