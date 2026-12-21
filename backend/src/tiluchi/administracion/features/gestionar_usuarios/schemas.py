from datetime import datetime

from pydantic import BaseModel


class UsuarioAdminSalida(BaseModel):
    id: str
    correo: str
    nombre: str | None
    rol: str
    activo: bool
    creado_en: datetime


class ListaUsuariosAdminSalida(BaseModel):
    items: list[UsuarioAdminSalida]
    total: int
    pagina: int
    tamano: int


class ActualizarEstadoUsuarioEntrada(BaseModel):
    activo: bool
