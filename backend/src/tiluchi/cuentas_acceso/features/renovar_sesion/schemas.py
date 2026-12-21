from pydantic import BaseModel


class RenovarSesionSalida(BaseModel):
    access_token: str
    token_type: str = "bearer"
