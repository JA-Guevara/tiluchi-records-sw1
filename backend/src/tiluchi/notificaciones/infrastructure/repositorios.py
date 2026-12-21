"""Repositorios SQLAlchemy del módulo notificaciones."""

from __future__ import annotations

import hashlib
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.notificaciones.domain.entidades import (
    Aviso,
    CanalPush,
    Dispositivo,
    Entrega,
    EntregaPendiente,
    EstadoEntrega,
    Preferencias,
    TipoAviso,
)
from tiluchi.notificaciones.domain.reglas import mensaje_de
from tiluchi.notificaciones.infrastructure.orm import (
    AvisoORM,
    DispositivoORM,
    EntregaORM,
    PreferenciasORM,
)


def hash_destino(destino: str) -> str:
    return hashlib.sha256(destino.encode("utf-8")).hexdigest()


def _aviso(f: AvisoORM) -> Aviso:
    return Aviso(
        id=f.id,
        usuario_id=f.user_id,
        tipo=TipoAviso(f.kind),
        titulo=f.title,
        cuerpo=f.body,
        enlace=f.link,
        creado_en=f.created_at,
        proceso_id=f.job_id,
        proyecto_id=f.project_id,
        estado_proceso=f.job_status,
        leido_en=f.read_at,
    )


def _dispositivo(f: DispositivoORM) -> Dispositivo:
    return Dispositivo(
        id=f.id,
        usuario_id=f.user_id,
        canal=CanalPush(f.channel),
        destino=f.target,
        creado_en=f.created_at,
        p256dh=f.p256dh,
        auth=f.auth,
        plataforma=f.platform,
        nombre=f.name,
        activo=f.active,
        ultimo_uso_en=f.last_used_at,
    )


def _entrega(f: EntregaORM) -> Entrega:
    return Entrega(
        id=f.id,
        aviso_id=f.notification_id,
        dispositivo_id=f.device_id,
        estado=EstadoEntrega(f.status),
        creada_en=f.created_at,
        intentos=f.attempts,
        proximo_intento_en=f.next_attempt_at,
        enviada_en=f.sent_at,
        error=f.error,
    )


class RepositorioAvisosSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def guardar_con_entregas(self, aviso: Aviso, entregas: list[Entrega]) -> Aviso:
        with self._fabrica() as db:
            db.add(
                AvisoORM(
                    id=aviso.id,
                    user_id=aviso.usuario_id,
                    kind=aviso.tipo.value,
                    title=aviso.titulo[:200],
                    body=aviso.cuerpo,
                    link=aviso.enlace,
                    project_id=aviso.proyecto_id,
                    job_id=aviso.proceso_id,
                    job_status=aviso.estado_proceso,
                    created_at=aviso.creado_en,
                    read_at=aviso.leido_en,
                )
            )
            db.flush()
            for e in entregas:
                db.add(
                    EntregaORM(
                        id=e.id,
                        notification_id=e.aviso_id,
                        device_id=e.dispositivo_id,
                        status=e.estado.value,
                        attempts=e.intentos,
                        next_attempt_at=e.proximo_intento_en,
                        created_at=e.creada_en,
                    )
                )
            db.commit()
        return aviso

    def listar(self, usuario_id: str, limite: int, solo_no_leidos: bool) -> list[Aviso]:
        with self._fabrica() as db:
            stmt = select(AvisoORM).where(AvisoORM.user_id == usuario_id)
            if solo_no_leidos:
                stmt = stmt.where(AvisoORM.read_at.is_(None))
            filas = db.scalars(
                stmt.order_by(AvisoORM.created_at.desc(), AvisoORM.id).limit(limite)
            ).all()
            return [_aviso(f) for f in filas]

    def contar_no_leidos(self, usuario_id: str) -> int:
        with self._fabrica() as db:
            return int(
                db.scalar(
                    select(func.count())
                    .select_from(AvisoORM)
                    .where(AvisoORM.user_id == usuario_id, AvisoORM.read_at.is_(None))
                )
                or 0
            )

    def marcar_leido(self, id: str, usuario_id: str, ahora: datetime) -> bool:
        with self._fabrica() as db:
            fila = db.scalar(
                select(AvisoORM).where(AvisoORM.id == id, AvisoORM.user_id == usuario_id)
            )
            if fila is None:
                return False
            if fila.read_at is None:
                fila.read_at = ahora
                db.commit()
            return True

    def marcar_todos_leidos(self, usuario_id: str, ahora: datetime) -> int:
        with self._fabrica() as db:
            res = db.execute(
                update(AvisoORM)
                .where(AvisoORM.user_id == usuario_id, AvisoORM.read_at.is_(None))
                .values(read_at=ahora)
            )
            db.commit()
            return int(res.rowcount or 0)

    def eliminar_de_usuario(self, usuario_id: str) -> None:
        with self._fabrica() as db:
            db.execute(delete(AvisoORM).where(AvisoORM.user_id == usuario_id))
            db.execute(delete(DispositivoORM).where(DispositivoORM.user_id == usuario_id))
            db.execute(delete(PreferenciasORM).where(PreferenciasORM.user_id == usuario_id))
            db.commit()

    def eliminar_de_proyecto(self, proyecto_id: str) -> None:
        with self._fabrica() as db:
            db.execute(delete(AvisoORM).where(AvisoORM.project_id == proyecto_id))
            db.commit()

    def obtener_preferencias(self, usuario_id: str) -> Preferencias:
        with self._fabrica() as db:
            fila = db.get(PreferenciasORM, usuario_id)
            if fila is None:
                return Preferencias(usuario_id)
            return Preferencias(
                usuario_id,
                push_habilitado=fila.push_enabled,
                tipos_silenciados=frozenset(
                    TipoAviso(t) for t in fila.muted_kinds if t in TipoAviso.__members__
                ),
            )

    def guardar_preferencias(self, preferencias: Preferencias) -> Preferencias:
        with self._fabrica() as db:
            fila = db.get(PreferenciasORM, preferencias.usuario_id)
            if fila is None:
                fila = PreferenciasORM(user_id=preferencias.usuario_id)
                db.add(fila)
            fila.push_enabled = preferencias.push_habilitado
            fila.muted_kinds = sorted(t.value for t in preferencias.tipos_silenciados)
            db.commit()
        return preferencias


class RepositorioDispositivosSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def registrar(self, dispositivo: Dispositivo) -> Dispositivo:
        clave = hash_destino(dispositivo.destino)
        with self._fabrica() as db:
            fila = db.scalar(select(DispositivoORM).where(DispositivoORM.target_hash == clave))
            if fila is None:
                fila = DispositivoORM(
                    id=dispositivo.id,
                    target=dispositivo.destino,
                    target_hash=clave,
                    created_at=dispositivo.creado_en,
                )
                db.add(fila)
            # Mismo navegador o celular con otra cuenta: el destino pasa al usuario actual.
            fila.user_id = dispositivo.usuario_id
            fila.channel = dispositivo.canal.value
            fila.p256dh = dispositivo.p256dh
            fila.auth = dispositivo.auth
            fila.platform = dispositivo.plataforma
            fila.name = dispositivo.nombre
            fila.active = True
            fila.last_used_at = dispositivo.ultimo_uso_en
            db.commit()
            db.refresh(fila)
            return _dispositivo(fila)

    def listar(self, usuario_id: str, solo_activos: bool = True) -> list[Dispositivo]:
        with self._fabrica() as db:
            stmt = select(DispositivoORM).where(DispositivoORM.user_id == usuario_id)
            if solo_activos:
                stmt = stmt.where(DispositivoORM.active.is_(True))
            return [_dispositivo(f) for f in db.scalars(stmt.order_by(DispositivoORM.created_at))]

    def desactivar(self, id: str) -> None:
        with self._fabrica() as db:
            db.execute(update(DispositivoORM).where(DispositivoORM.id == id).values(active=False))
            db.execute(
                update(EntregaORM)
                .where(EntregaORM.device_id == id, EntregaORM.status == EstadoEntrega.PENDIENTE.value)
                .values(status=EstadoEntrega.FALLIDA.value, error="Dispositivo desactivado.")
            )
            db.commit()

    def eliminar(self, id: str, usuario_id: str) -> bool:
        with self._fabrica() as db:
            res = db.execute(
                delete(DispositivoORM).where(
                    DispositivoORM.id == id, DispositivoORM.user_id == usuario_id
                )
            )
            db.commit()
            return bool(res.rowcount)

    def eliminar_por_destino(self, destino: str, usuario_id: str) -> bool:
        with self._fabrica() as db:
            res = db.execute(
                delete(DispositivoORM).where(
                    DispositivoORM.target_hash == hash_destino(destino),
                    DispositivoORM.user_id == usuario_id,
                )
            )
            db.commit()
            return bool(res.rowcount)


class RepositorioEntregasSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def pendientes(self, ahora: datetime, limite: int) -> list[EntregaPendiente]:
        with self._fabrica() as db:
            filas = db.execute(
                select(EntregaORM, DispositivoORM, AvisoORM)
                .join(DispositivoORM, DispositivoORM.id == EntregaORM.device_id)
                .join(AvisoORM, AvisoORM.id == EntregaORM.notification_id)
                .where(
                    EntregaORM.status == EstadoEntrega.PENDIENTE.value,
                    EntregaORM.next_attempt_at <= ahora,
                    DispositivoORM.active.is_(True),
                )
                .order_by(EntregaORM.created_at)
                .limit(limite)
            ).all()
            return [
                EntregaPendiente(_entrega(e), _dispositivo(d), mensaje_de(_aviso(a)))
                for e, d, a in filas
            ]

    def marcar_enviada(self, entrega_id: str, ahora: datetime) -> None:
        with self._fabrica() as db:
            entrega = db.get(EntregaORM, entrega_id)
            if entrega is None:
                return
            entrega.status = EstadoEntrega.ENVIADA.value
            entrega.attempts += 1
            entrega.sent_at = ahora
            entrega.error = None
            db.execute(
                update(DispositivoORM)
                .where(DispositivoORM.id == entrega.device_id)
                .values(last_used_at=ahora)
            )
            db.commit()

    def programar_reintento(
        self, entrega_id: str, intentos: int, proximo: datetime, error: str | None
    ) -> None:
        with self._fabrica() as db:
            db.execute(
                update(EntregaORM)
                .where(EntregaORM.id == entrega_id)
                .values(attempts=intentos, next_attempt_at=proximo, error=error)
            )
            db.commit()

    def marcar_fallida(self, entrega_id: str, intentos: int, error: str | None) -> None:
        with self._fabrica() as db:
            db.execute(
                update(EntregaORM)
                .where(EntregaORM.id == entrega_id)
                .values(status=EstadoEntrega.FALLIDA.value, attempts=intentos, error=error)
            )
            db.commit()
