"""Motor SQLAlchemy 2 síncrono y fábrica de sesiones."""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def crear_engine(database_url: str) -> Engine:
    kwargs: dict = {"future": True, "pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if database_url.endswith(":memory:"):
            kwargs["poolclass"] = StaticPool
    else:
        # API y worker juntos: máximo 2 × (5 + 3) = 16 conexiones, por debajo del límite
        # de 20 del usuario de la base. Se reciclan antes de que la red las corte por inactividad.
        # Base remota (VM de AWS, ~150-300 ms por viaje): sin pre_ping, que añade un viaje
        # por consulta; las conexiones caídas se detectan con keepalive de TCP y se reciclan.
        kwargs.update(
            pool_size=5,
            max_overflow=3,
            pool_recycle=600,
            pool_timeout=30,
            pool_pre_ping=False,
            connect_args={
                "keepalives": 1,
                "keepalives_idle": 30,
                "keepalives_interval": 10,
                "keepalives_count": 3,
                "connect_timeout": 10,
            },
        )
    return create_engine(database_url, **kwargs)


def crear_fabrica_sesiones(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
