from pydantic import BaseModel, EmailStr, Field


class RegistroEntrada(BaseModel):
    correo: EmailStr
    contrasena: str = Field(..., min_length=8, max_length=128)
    nombre: str | None = Field(default=None, max_length=120)


class UsuarioSalida(BaseModel):
    id: str
    correo: str
    nombre: str | None
    telefono: str | None = None
    rol: str


class RegistroSalida(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioSalida
