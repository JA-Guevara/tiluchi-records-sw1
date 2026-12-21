"""Repositorios SQLAlchemy de cuentas_acceso."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.cuentas_acceso.domain.entidades import (
    SesionRefresh,
    TokenRestablecimiento,
    Usuario,
)
from tiluchi.cuentas_acceso.infrastructure.mapeadores import (
    reset_desde_orm,
    sesion_desde_orm,
    usuario_desde_orm,
)
from tiluchi.cuentas_acceso.infrastructure.orm import (
    SesionRefreshORM,
    TokenResetORM,
    UsuarioORM,
)


class RepositorioUsuariosSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def buscar_por_id(self, usuario_id: str) -> Usuario | None:
        with self._fabrica() as db:
            fila = db.get(UsuarioORM, usuario_id)
            return usuario_desde_orm(fila) if fila else None

    def buscar_por_correo(self, correo: str) -> Usuario | None:
        with self._fabrica() as db:
            fila = db.scalar(select(UsuarioORM).where(UsuarioORM.email == correo.lower()))
            return usuario_desde_orm(fila) if fila else None

    def listar(
        self, *, busqueda: str | None = None, offset: int = 0, limite: int = 50
    ) -> tuple[list[Usuario], int]:
        with self._fabrica() as db:
            stmt = select(UsuarioORM)
            count_stmt = select(func.count()).select_from(UsuarioORM)
            if busqueda:
                patron = f"%{busqueda.strip().lower()}%"
                filtro = or_(
                    func.lower(UsuarioORM.email).like(patron),
                    func.lower(func.coalesce(UsuarioORM.name, "")).like(patron),
                )
                stmt = stmt.where(filtro)
                count_stmt = count_stmt.where(filtro)
            total = int(db.scalar(count_stmt) or 0)
            filas = db.scalars(
                stmt.order_by(UsuarioORM.created_at.desc()).offset(offset).limit(limite)
            ).all()
            return [usuario_desde_orm(f) for f in filas], total

    def guardar(self, usuario: Usuario) -> Usuario:
        with self._fabrica() as db:
            fila = db.get(UsuarioORM, usuario.id)
            if fila is None:
                fila = UsuarioORM(
                    id=usuario.id,
                    email=usuario.correo,
                    password_hash=usuario.hash_contrasena,
                    name=usuario.nombre,
                    phone=usuario.telefono,
                    role=usuario.rol.value,
                    is_active=usuario.activo,
                    created_at=usuario.creado_en,
                    updated_at=usuario.actualizado_en,
                )
                db.add(fila)
            else:
                fila.email = usuario.correo
                fila.password_hash = usuario.hash_contrasena
                fila.name = usuario.nombre
                fila.phone = usuario.telefono
                fila.role = usuario.rol.value
                fila.is_active = usuario.activo
                fila.updated_at = usuario.actualizado_en
            db.commit()
            db.refresh(fila)
            return usuario_desde_orm(fila)

    def eliminar(self, usuario_id: str) -> None:
        with self._fabrica() as db:
            fila = db.get(UsuarioORM, usuario_id)
            if fila is not None:
                db.delete(fila)
                db.commit()


class RepositorioSesionesSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def guardar(self, sesion: SesionRefresh) -> SesionRefresh:
        with self._fabrica() as db:
            fila = SesionRefreshORM(
                id=sesion.id,
                user_id=sesion.usuario_id,
                token_hash=sesion.token_hash,
                family_id=sesion.familia_id,
                expires_at=sesion.expira_en,
                revoked_at=sesion.revocado_en,
                user_agent=sesion.user_agent,
                ip_address=sesion.ip,
                created_at=sesion.creado_en,
            )
            db.add(fila)
            db.commit()
            db.refresh(fila)
            return sesion_desde_orm(fila)

    def buscar_por_hash(self, token_hash: str) -> SesionRefresh | None:
        with self._fabrica() as db:
            fila = db.scalar(
                select(SesionRefreshORM).where(SesionRefreshORM.token_hash == token_hash)
            )
            return sesion_desde_orm(fila) if fila else None

    def revocar_por_id(self, sesion_id: str, momento: datetime) -> None:
        with self._fabrica() as db:
            db.execute(
                update(SesionRefreshORM)
                .where(SesionRefreshORM.id == sesion_id)
                .values(revoked_at=momento)
            )
            db.commit()

    def revocar_familia(self, familia_id: str, momento: datetime) -> None:
        with self._fabrica() as db:
            db.execute(
                update(SesionRefreshORM)
                .where(
                    SesionRefreshORM.family_id == familia_id,
                    SesionRefreshORM.revoked_at.is_(None),
                )
                .values(revoked_at=momento)
            )
            db.commit()

    def revocar_todas_de_usuario(self, usuario_id: str, momento: datetime) -> int:
        with self._fabrica() as db:
            res = db.execute(
                update(SesionRefreshORM)
                .where(
                    SesionRefreshORM.user_id == usuario_id,
                    SesionRefreshORM.revoked_at.is_(None),
                )
                .values(revoked_at=momento)
            )
            db.commit()
            return int(res.rowcount or 0)


class RepositorioResetSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def guardar(self, token: TokenRestablecimiento) -> TokenRestablecimiento:
        with self._fabrica() as db:
            fila = TokenResetORM(
                id=token.id,
                user_id=token.usuario_id,
                token_hash=token.token_hash,
                expires_at=token.expira_en,
                used_at=token.usado_en,
                created_at=token.creado_en,
            )
            db.add(fila)
            db.commit()
            db.refresh(fila)
            return reset_desde_orm(fila)

    def buscar_por_hash(self, token_hash: str) -> TokenRestablecimiento | None:
        with self._fabrica() as db:
            fila = db.scalar(
                select(TokenResetORM).where(TokenResetORM.token_hash == token_hash)
            )
            return reset_desde_orm(fila) if fila else None

    def marcar_usado(self, token_id: str, momento: datetime) -> None:
        with self._fabrica() as db:
            db.execute(
                update(TokenResetORM).where(TokenResetORM.id == token_id).values(used_at=momento)
            )
            db.commit()
