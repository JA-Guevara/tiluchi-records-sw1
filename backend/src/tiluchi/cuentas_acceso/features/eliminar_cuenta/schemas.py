from pydantic import BaseModel, Field


class EliminarCuentaEntrada(BaseModel):
    contrasena_actual: str = Field(min_length=1, max_length=128)
    confirmar: bool = False


class EliminarCuentaSalida(BaseModel):
    mensaje: str
