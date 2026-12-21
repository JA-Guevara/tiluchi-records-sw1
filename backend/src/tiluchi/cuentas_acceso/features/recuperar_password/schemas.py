from pydantic import BaseModel, Field


class SolicitarRecuperacionEntrada(BaseModel):
    correo: str


class SolicitarRecuperacionSalida(BaseModel):
    mensaje: str


class RestablecerContrasenaEntrada(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    nueva_contrasena: str = Field(min_length=8, max_length=128)


class RestablecerContrasenaSalida(BaseModel):
    mensaje: str
