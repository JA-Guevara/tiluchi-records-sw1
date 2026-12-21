from pydantic import BaseModel, Field


class PedirIdeasGuionEntrada(BaseModel):
    tematica: str = Field(min_length=3, max_length=1000)
    estilo_visual: str = Field(default="cinematografico", max_length=40)
    cantidad_escenas: int = Field(default=4, ge=2, le=12)


class EscenaPropuestaSalida(BaseModel):
    titulo: str
    descripcion: str
    prompt_visual: str
    movimiento: str


class IdeasGuionSalida(BaseModel):
    proyecto_id: str
    estilo_visual: str
    proveedor: str
    escenas: list[EscenaPropuestaSalida]


class PedirPublicacionEntrada(BaseModel):
    plataforma: str = Field(default="youtube", max_length=40)
    genero_musical: str | None = Field(default=None, max_length=80)
    notas: str | None = Field(default=None, max_length=600)


class PublicacionSugeridaSalida(BaseModel):
    proyecto_id: str
    titulo: str
    descripcion: str
    etiquetas: list[str]
    proveedor: str
