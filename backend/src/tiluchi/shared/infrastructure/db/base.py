"""Base declarativa SQLAlchemy 2 y Unidad de Trabajo síncrona."""

from typing import Any

from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


class UnidadTrabajoSqlAlchemy:
    """Gestiona una transacción atómica por caso de uso."""

    def __init__(self, fabrica_sesiones: sessionmaker[Session]) -> None:
        self._fabrica = fabrica_sesiones
        self.session: Session | None = None

    def __enter__(self) -> "UnidadTrabajoSqlAlchemy":
        self.session = self._fabrica()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self.session is None:
            return
        try:
            if exc_type is not None:
                self.session.rollback()
        finally:
            self.session.close()
            self.session = None

    def commit(self) -> None:
        if self.session is not None:
            self.session.commit()

    def rollback(self) -> None:
        if self.session is not None:
            self.session.rollback()
