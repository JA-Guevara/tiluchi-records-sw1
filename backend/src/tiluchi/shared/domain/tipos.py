"""Tipos e identificadores compartidos del dominio (Python puro)."""

from dataclasses import dataclass
from typing import Generic, TypeVar
from uuid import uuid4

T = TypeVar("T")


def nuevo_id() -> str:
    return str(uuid4())


@dataclass(frozen=True)
class ParametrosPagina:
    pagina: int = 1
    tamano: int = 20

    @property
    def offset(self) -> int:
        return (max(1, self.pagina) - 1) * max(1, min(self.tamano, 100))

    @property
    def limite(self) -> int:
        return max(1, min(self.tamano, 100))


@dataclass(frozen=True)
class Pagina(Generic[T]):
    items: list[T]
    total: int
    pagina: int
    tamano: int


@dataclass(frozen=True)
class MetadatosObjeto:
    existe: bool
    tamano_bytes: int | None = None
    tipo_mime: str | None = None
