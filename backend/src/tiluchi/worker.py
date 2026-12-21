"""Worker independiente de procesos largos (`python -m tiluchi.worker`).

Cumple RNF-01 (1 GPU a la vez), RNF-02 (recuperación tras reinicio), RF-23 (limpieza periódica)
y NRF-02 (envío push): un hilo aparte despacha los avisos aunque la GPU esté ocupada con un proceso largo.
"""

from __future__ import annotations

import logging
import signal
import threading
import time
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.config.contenedor import inicializar_contenedor
from tiluchi.config.settings import Settings, obtener_settings
from tiluchi.notificaciones import api as notificaciones_api
from tiluchi.orquestacion_procesos import api as procesos_api

logger = logging.getLogger("tiluchi.worker")


def ejecutar_ciclo_unico() -> bool:
    """Ejecuta un proceso pendiente si existe; retorna True si se ejecutó alguno."""
    procesado = procesos_api.procesar_siguiente_pendiente()
    if procesado is not None:
        logger.info(
            "Proceso %s (%s) terminó ciclo en estado %s (%d%%)",
            procesado.id,
            procesado.tipo.value,
            procesado.estado.value,
            procesado.progreso,
        )
        return True
    return False


SEGUNDOS_ENTRE_DESPACHOS = 2.0


def _despachar_push_en_bucle(detener: threading.Event) -> None:
    """Envía las notificaciones push pendientes cada pocos segundos, sin bloquear la cola de GPU."""
    while not detener.is_set():
        try:
            enviadas = notificaciones_api.despachar_pendientes()
            if enviadas:
                logger.info("Se enviaron %d notificación(es) push.", enviadas)
        except Exception:
            logger.exception("Error al despachar notificaciones push; se reintentará.")
        detener.wait(SEGUNDOS_ENTRE_DESPACHOS)


def ejecutar_worker(settings: Settings | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    cfg = settings or obtener_settings()
    inicializar_contenedor(cfg, crear_tablas=cfg.APP_ENV != "production")

    recuperados = procesos_api.recuperar_procesos_abandonados(
        minutos_inactivo=cfg.WORKER_STALE_MINUTES
    )
    if recuperados:
        logger.warning("Se recuperaron %d proceso(s) abandonado(s) al arrancar.", recuperados)

    detener = False
    detener_push = threading.Event()
    hilo_push = threading.Thread(
        target=_despachar_push_en_bucle, args=(detener_push,), name="despacho-push", daemon=True
    )
    hilo_push.start()
    logger.info("Canales push: %s", notificaciones_api.estado_canales())

    def _manejar_senal(_signum: int, _frame: Any) -> None:
        nonlocal detener
        logger.info("Señal de apagado recibida; terminando worker ordenadamente...")
        detener = True
        detener_push.set()

    signal.signal(signal.SIGINT, _manejar_senal)
    signal.signal(signal.SIGTERM, _manejar_senal)

    logger.info("Worker de TiluchiRecords iniciado (intervalo=%.1fs).", cfg.WORKER_POLL_SECONDS)
    ultima_limpieza = time.monotonic()
    ultima_recuperacion = ultima_limpieza

    while not detener:
        try:
            hubo_trabajo = ejecutar_ciclo_unico()
            ahora_mono = time.monotonic()
            if ahora_mono - ultima_recuperacion >= min(60.0, cfg.WORKER_STALE_MINUTES * 30.0):
                recuperados = procesos_api.recuperar_procesos_abandonados(
                    minutos_inactivo=cfg.WORKER_STALE_MINUTES
                )
                if recuperados:
                    logger.warning("Se recuperaron %d procesos abandonados.", recuperados)
                ultima_recuperacion = ahora_mono
            if ahora_mono - ultima_limpieza >= 900.0:
                limpiados = activos_api.limpiar_huerfanos_expirados(antiguedad_minutos=60)
                if limpiados:
                    logger.info("Limpieza automática eliminó %d subida(s) huérfana(s).", limpiados)
                ultima_limpieza = ahora_mono
            if not hubo_trabajo:
                time.sleep(cfg.WORKER_POLL_SECONDS)
        except Exception:
            logger.exception("Error inesperado en el ciclo del worker; reintentando...")
            time.sleep(max(2.0, cfg.WORKER_POLL_SECONDS))

    detener_push.set()
    hilo_push.join(timeout=5)
    logger.info("Worker detenido.")


if __name__ == "__main__":
    ejecutar_worker()
