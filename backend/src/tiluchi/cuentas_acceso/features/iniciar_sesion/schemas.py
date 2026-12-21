from pydantic import BaseModel, EmailStr, Field


class InicioSesionEntrada(BaseModel):
    correo: EmailStr
    contrasena: str = Field(..., min_length=1, max_length=128)


class UsuarioSesionSalida(BaseModel):
    id: str
    correo: str
    nombre: str | None
    telefono: str | None = None
    rol: str


class InicioSesionSalida(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioSesionSalida
