from pydantic import BaseModel, Field


class TipoAvisoSalida(BaseModel):
    tipo: str
    nombre: str


class PreferenciasSalida(BaseModel):
    push_habilitado: bool
    tipos_silenciados: list[str]
    tipos_disponibles: list[TipoAvisoSalida]


class PreferenciasEntrada(BaseModel):
    push_habilitado: bool
    tipos_silenciados: list[str] = Field(default_factory=list, max_length=20)
