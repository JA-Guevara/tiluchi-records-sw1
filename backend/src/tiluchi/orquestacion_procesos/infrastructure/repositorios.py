"""Repositorio y cola SQLAlchemy de orquestacion_procesos (SKIP LOCKED en Postgres)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, func, select, text, update
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.orquestacion_procesos.domain.entidades import (
    EtapaProceso,
    Proceso,
)
from tiluchi.orquestacion_procesos.infrastructure.mapeadores import (
    etapa_desde_orm,
    proceso_desde_orm,
)
from tiluchi.orquestacion_procesos.infrastructure.orm import (
    EtapaORM,
    ProcesoORM,
)
from tiluchi.shared.domain.enums import JobStatus

_ESTADOS_ACTIVOS = [
    JobStatus.PENDING.value,
    JobStatus.PROCESSING.value,
    JobStatus.WAITING_USER.value,
]


class RepositorioProcesosSql:
    def __init__(self, fabrica: sessionmaker[Session]) -> None:
        self._fabrica = fabrica

    def buscar_por_id(self, proceso_id: str) -> Proceso | None:
        with self._fabrica() as db:
            fila = db.get(ProcesoORM, proceso_id)
            return proceso_desde_orm(fila) if fila else None

    def listar_por_proyecto(
        self, proyecto_id: str, *, estado: JobStatus | None = None
    ) -> list[Proceso]:
        with self._fabrica() as db:
            stmt = select(ProcesoORM).where(ProcesoORM.project_id == proyecto_id)
            if estado is not None:
                stmt = stmt.where(ProcesoORM.status == estado.value)
            filas = db.scalars(stmt.order_by(ProcesoORM.created_at.desc())).all()
            return [proceso_desde_orm(f) for f in filas]

    def listar_todos(
        self,
        *,
        estado: JobStatus | None = None,
        offset: int = 0,
        limite: int = 50,
    ) -> tuple[list[Proceso], int]:
        with self._fabrica() as db:
            stmt = select(ProcesoORM)
            count_stmt = select(func.count()).select_from(ProcesoORM)
            if estado is not None:
                stmt = stmt.where(ProcesoORM.status == estado.value)
                count_stmt = count_stmt.where(ProcesoORM.status == estado.value)
            total = int(db.scalar(count_stmt) or 0)
            filas = db.scalars(
                stmt.order_by(ProcesoORM.created_at.desc()).offset(offset).limit(limite)
            ).all()
            return [proceso_desde_orm(f) for f in filas], total

    def listar_recientes_usuario(self, usuario_id: str, limite: int = 10) -> list[Proceso]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(ProcesoORM)
                .where(ProcesoORM.user_id == usuario_id)
                .order_by(ProcesoORM.created_at.desc())
                .limit(limite)
            ).all()
            return [proceso_desde_orm(f) for f in filas]

    def guardar(self, proceso: Proceso) -> Proceso:
        with self._fabrica() as db:
            fila = db.get(ProcesoORM, proceso.id, with_for_update=True)
            if fila is None:
                fila = ProcesoORM(
                    id=proceso.id,
                    project_id=proceso.proyecto_id,
                    user_id=proceso.usuario_id,
                    job_type=proceso.tipo.value,
                    status=proceso.estado.value,
                    progress=proceso.progreso,
                    current_step=proceso.paso_actual,
                    current_stage=proceso.etapa_actual,
                    requires_gpu=proceso.requiere_gpu,
                    input_json=dict(proceso.entrada),
                    intermediate_json=dict(proceso.estado_intermedio),
                    result_json=dict(proceso.resultado) if proceso.resultado is not None else None,
                    referenced_asset_ids=list(proceso.activos_referenciados),
                    error_message=proceso.mensaje_error,
                    error_code=proceso.codigo_error,
                    attempts=proceso.intentos,
                    max_attempts=proceso.max_intentos,
                    estimated_seconds=proceso.tiempo_estimado_segundos,
                    started_at=proceso.iniciado_en,
                    completed_at=proceso.completado_en,
                    created_at=proceso.creado_en,
                    updated_at=proceso.actualizado_en,
                )
                db.add(fila)
            else:
                fila.status = proceso.estado.value
                fila.progress = proceso.progreso
                fila.current_step = proceso.paso_actual
                fila.current_stage = proceso.etapa_actual
                fila.input_json = dict(proceso.entrada)
                fila.intermediate_json = dict(proceso.estado_intermedio)
                fila.result_json = (
                    dict(proceso.resultado) if proceso.resultado is not None else None
                )
                fila.referenced_asset_ids = list(proceso.activos_referenciados)
                fila.error_message = proceso.mensaje_error
                fila.error_code = proceso.codigo_error
                fila.attempts = proceso.intentos
                fila.max_attempts = proceso.max_intentos
                fila.estimated_seconds = proceso.tiempo_estimado_segundos
                fila.started_at = proceso.iniciado_en
                fila.completed_at = proceso.completado_en
                fila.updated_at = proceso.actualizado_en
            db.commit()
            db.refresh(fila)
            return proceso_desde_orm(fila)

    def guardar_etapas(self, etapas: list[EtapaProceso]) -> list[EtapaProceso]:
        with self._fabrica() as db:
            salida: list[EtapaProceso] = []
            for etapa in etapas:
                fila = db.get(EtapaORM, etapa.id)
                if fila is None:
                    fila = EtapaORM(
                        id=etapa.id,
                        job_id=etapa.proceso_id,
                        name=etapa.nombre,
                        order_index=etapa.orden,
                        status=etapa.estado.value,
                        progress=etapa.progreso,
                        message=etapa.mensaje,
                        started_at=etapa.iniciada_en,
                        completed_at=etapa.completada_en,
                    )
                    db.add(fila)
                else:
                    fila.status = etapa.estado.value
                    fila.progress = etapa.progreso
                    fila.message = etapa.mensaje
                    fila.started_at = etapa.iniciada_en
                    fila.completed_at = etapa.completada_en
                salida.append(etapa)
            db.commit()
            return salida

    def listar_etapas(self, proceso_id: str) -> list[EtapaProceso]:
        with self._fabrica() as db:
            filas = db.scalars(
                select(EtapaORM)
                .where(EtapaORM.job_id == proceso_id)
                .order_by(EtapaORM.order_index.asc())
            ).all()
            return [etapa_desde_orm(f) for f in filas]

    def reclamar_siguiente_pendiente(
        self, ahora: datetime, *, permitir_gpu: bool = True
    ) -> Proceso | None:
        """Toma atómicamente el siguiente proceso PENDING respetando RNF-01 (1 GPU a la vez).

        Con ``permitir_gpu=False`` (IA local apagada) solo toma procesos sin GPU y los de GPU
        siguen esperando en la cola sin gastar intentos.
        """
        with self._fabrica() as db:
            dialecto = db.bind.dialect.name if db.bind is not None else ""
            if dialecto == "postgresql":
                db.execute(text("SELECT pg_advisory_xact_lock(683421)"))
            gpu_en_curso = db.scalar(
                select(func.count())
                .select_from(ProcesoORM)
                .where(
                    ProcesoORM.status == JobStatus.PROCESSING.value,
                    ProcesoORM.requires_gpu.is_(True),
                )
            )
            stmt = select(ProcesoORM).where(ProcesoORM.status == JobStatus.PENDING.value)
            if not permitir_gpu or (gpu_en_curso and int(gpu_en_curso) > 0):
                stmt = stmt.where(ProcesoORM.requires_gpu.is_(False))
            stmt = stmt.order_by(ProcesoORM.created_at.asc()).limit(1)

            if dialecto == "postgresql":
                stmt = stmt.with_for_update(skip_locked=True)

            fila = db.scalar(stmt)
            if fila is None:
                return None

            fila.status = JobStatus.PROCESSING.value
            if fila.started_at is None:
                fila.started_at = ahora
            fila.attempts = int(fila.attempts) + 1
            fila.error_message = None
            fila.error_code = None
            fila.updated_at = ahora
            db.commit()
            db.refresh(fila)
            return proceso_desde_orm(fila)

    def registrar_heartbeat(self, proceso_id: str, ahora: datetime) -> None:
        with self._fabrica() as db:
            db.execute(
                update(ProcesoORM)
                .where(ProcesoORM.id == proceso_id, ProcesoORM.status == JobStatus.PROCESSING.value)
                .values(updated_at=ahora)
            )
            db.commit()

    def recuperar_abandonados(self, limite_fecha: datetime, ahora: datetime) -> int:
        """RNF-02: devuelve a PENDING los procesos atascados en PROCESSING tras un reinicio."""
        with self._fabrica() as db:
            res = db.execute(
                update(ProcesoORM)
                .where(
                    ProcesoORM.status == JobStatus.PROCESSING.value,
                    ProcesoORM.updated_at < limite_fecha,
                )
                .values(
                    status=JobStatus.PENDING.value,
                    updated_at=ahora,
                    error_message="Recuperado automáticamente tras reinicio del worker.",
                )
            )
            db.commit()
            return int(res.rowcount or 0)

    def posicion_en_cola(self, proceso_id: str) -> int | None:
        with self._fabrica() as db:
            fila = db.get(ProcesoORM, proceso_id)
            if fila is None or fila.status != JobStatus.PENDING.value:
                return None
            adelante = db.scalar(
                select(func.count())
                .select_from(ProcesoORM)
                .where(
                    ProcesoORM.status == JobStatus.PENDING.value,
                    ProcesoORM.created_at <= fila.created_at,
                )
            )
            return int(adelante or 1)

    def hay_gpu_activa(self) -> bool:
        with self._fabrica() as db:
            total = db.scalar(
                select(func.count())
                .select_from(ProcesoORM)
                .where(
                    ProcesoORM.status == JobStatus.PROCESSING.value,
                    ProcesoORM.requires_gpu.is_(True),
                )
            )
            return int(total or 0) > 0

    def contar_pendientes(self) -> int:
        with self._fabrica() as db:
            total = db.scalar(
                select(func.count())
                .select_from(ProcesoORM)
                .where(ProcesoORM.status == JobStatus.PENDING.value)
            )
            return int(total or 0)

    def contar_activos_usuario(self, usuario_id: str) -> int:
        with self._fabrica() as db:
            total = db.scalar(
                select(func.count())
                .select_from(ProcesoORM)
                .where(
                    ProcesoORM.user_id == usuario_id,
                    ProcesoORM.status.in_(_ESTADOS_ACTIVOS),
                )
            )
            return int(total or 0)

    def contar_completados_usuario(self, usuario_id: str) -> int:
        with self._fabrica() as db:
            total = db.scalar(
                select(func.count())
                .select_from(ProcesoORM)
                .where(
                    ProcesoORM.user_id == usuario_id,
                    ProcesoORM.status == JobStatus.COMPLETED.value,
                )
            )
            return int(total or 0)

    def contar_activos_por_proyectos(self, proyecto_ids: list[str]) -> dict[str, int]:
        if not proyecto_ids:
            return {}
        with self._fabrica() as db:
            filas = db.execute(
                select(ProcesoORM.project_id, func.count())
                .where(
                    ProcesoORM.project_id.in_(proyecto_ids),
                    ProcesoORM.status.in_(_ESTADOS_ACTIVOS),
                )
                .group_by(ProcesoORM.project_id)
            ).all()
            return {str(pid): int(cnt) for pid, cnt in filas}

    def activo_esta_en_uso(self, activo_id: str) -> bool:
        with self._fabrica() as db:
            filas = db.scalars(
                select(ProcesoORM.referenced_asset_ids).where(
                    ProcesoORM.status.in_(_ESTADOS_ACTIVOS)
                )
            ).all()
            for lista in filas:
                if lista and activo_id in lista:
                    return True
            return False

    def eliminar_de_proyecto(self, proyecto_id: str) -> int:
        with self._fabrica() as db:
            jobs = select(ProcesoORM.id).where(ProcesoORM.project_id == proyecto_id)
            db.execute(delete(EtapaORM).where(EtapaORM.job_id.in_(jobs)))
            res = db.execute(delete(ProcesoORM).where(ProcesoORM.project_id == proyecto_id))
            db.commit()
            return int(res.rowcount or 0)
