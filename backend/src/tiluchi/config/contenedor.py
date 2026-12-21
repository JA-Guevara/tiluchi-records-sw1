"""Raíz de Composición global (Regla 8: único lugar que ensambla todos los módulos)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.activos_multimedia import contenedor as activos_cont
from tiluchi.activos_multimedia.domain.entidades import LimitesActivoUsuario
from tiluchi.administracion import api as admin_api
from tiluchi.administracion import contenedor as admin_cont
from tiluchi.asistente_creativo import api as asistente_api
from tiluchi.asistente_creativo import contenedor as asistente_cont
from tiluchi.config.base_datos import crear_engine, crear_fabrica_sesiones
from tiluchi.config.settings import Settings, obtener_settings
from tiluchi.cuentas_acceso import api as cuentas_api
from tiluchi.cuentas_acceso import contenedor as cuentas_cont
from tiluchi.estudio_karaoke import api as karaoke_api
from tiluchi.estudio_karaoke import contenedor as karaoke_cont
from tiluchi.notificaciones import api as notificaciones_api
from tiluchi.notificaciones import contenedor as notificaciones_cont
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.orquestacion_procesos import contenedor as procesos_cont
from tiluchi.produccion_videoclip import api as videoclip_api
from tiluchi.produccion_videoclip import contenedor as videoclip_cont
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.proyectos_estudio import contenedor as proyectos_cont
from tiluchi.proyectos_estudio.domain.entidades import MetricasDashboard
from tiluchi.reemplazo_facial import api as facial_api
from tiluchi.reemplazo_facial import contenedor as facial_cont
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import (
    AlmacenamientoPort,
    BusEventosPort,
    HasherContrasenaPort,
    LimitadorIntentosPort,
    ProveedorTokenPort,
    RelojPort,
)
from tiluchi.shared.infrastructure.almacenamiento.local import AlmacenamientoLocal
from tiluchi.shared.infrastructure.almacenamiento.s3 import AlmacenamientoS3
from tiluchi.shared.infrastructure.db.base import Base
from tiluchi.shared.infrastructure.eventos.bus_memoria import BusEventosMemoria
from tiluchi.shared.infrastructure.ia_local.cliente_ollama import ClienteOllama
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)
from tiluchi.shared.infrastructure.ia_local.disponibilidad import DisponibilidadServidorModelos
from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM
from tiluchi.shared.infrastructure.llm.cliente_gemini import ClienteGemini
from tiluchi.shared.infrastructure.seguridad.hasher_bcrypt import HasherBcrypt, RelojUtc
from tiluchi.shared.infrastructure.seguridad.limitador_memoria import (
    LimitadorIntentosMemoria,
)
from tiluchi.shared.infrastructure.seguridad.tokens_jwt import ProveedorTokensJwt
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    configurar_resolutor_usuario,
)


def cargar_modelos_orm() -> None:
    """Importa todos los modelos ORM para registrar las tablas en Base.metadata."""
    import tiluchi.activos_multimedia.infrastructure.orm  # noqa: F401
    import tiluchi.administracion.infrastructure.orm  # noqa: F401
    import tiluchi.asistente_creativo.infrastructure.orm  # noqa: F401
    import tiluchi.cuentas_acceso.infrastructure.orm  # noqa: F401
    import tiluchi.notificaciones.infrastructure.orm  # noqa: F401
    import tiluchi.orquestacion_procesos.infrastructure.orm  # noqa: F401
    import tiluchi.proyectos_estudio.infrastructure.orm  # noqa: F401
    import tiluchi.reemplazo_facial.infrastructure.orm  # noqa: F401


class _LimpiadorDatosUsuario:
    def limpiar_datos_de_usuario(self, usuario_id: str) -> None:
        proyecto_ids = proyectos_api.listar_ids_proyectos_usuario(usuario_id)
        for pid in proyecto_ids:
            asistente_api.eliminar_conversaciones_de_proyecto(pid)
            procesos_api.eliminar_procesos_de_proyecto(pid)
            activos_api.eliminar_activos_de_proyecto(pid)
        facial_api.purgar_consentimientos_de_usuario(usuario_id)
        notificaciones_api.eliminar_datos_de_usuario(usuario_id)
        proyectos_api.eliminar_proyectos_de_usuario(usuario_id)


class _LimpiadorProyecto:
    def limpiar_proyecto(self, proyecto_id: str) -> None:
        notificaciones_api.eliminar_avisos_de_proyecto(proyecto_id)
        asistente_api.eliminar_conversaciones_de_proyecto(proyecto_id)
        procesos_api.eliminar_procesos_de_proyecto(proyecto_id)
        activos_api.eliminar_activos_de_proyecto(proyecto_id)


class _DuplicadorReferenciasProyecto:
    def duplicar_referencias(
        self, proyecto_origen_id: str, proyecto_destino_id: str, usuario_id: str
    ) -> dict[str, str]:
        return activos_api.duplicar_referencias_proyecto(
            proyecto_origen_id, proyecto_destino_id, usuario_id
        )


class _MetricasDashboard:
    def obtener_metricas(
        self, usuario_id: str, proyecto_ids: list[str]
    ) -> MetricasDashboard:
        activos_por_proy = activos_api.contar_activos_por_proyectos(proyecto_ids)
        procesos_por_proy = procesos_api.contar_activos_por_proyectos(proyecto_ids)
        conteo = {
            pid: {
                "activos": activos_por_proy.get(pid, 0),
                "procesos_activos": procesos_por_proy.get(pid, 0),
            }
            for pid in proyecto_ids
        }
        resultados = [
            {
                "id": a.id,
                "proyecto_id": a.proyecto_id,
                "tipo": a.tipo.value,
                "nombre_archivo": a.nombre_archivo,
                "creado_en": a.creado_en.isoformat(),
            }
            for a in activos_api.listar_recientes_generados(usuario_id, limite=8)
        ]
        recientes_proc = [
            {
                "id": p.id,
                "proyecto_id": p.proyecto_id,
                "tipo": p.tipo.value,
                "estado": p.estado.value,
                "progreso": p.progreso,
                "etapa_actual": p.etapa_actual,
                "actualizado_en": p.actualizado_en.isoformat(),
            }
            for p in procesos_api.listar_recientes_usuario(usuario_id, limite=8)
        ]
        return MetricasDashboard(
            procesos_activos=procesos_api.contar_activos_usuario(usuario_id),
            procesos_completados=procesos_api.contar_completados_usuario(usuario_id),
            total_activos=sum(activos_por_proy.values()),
            resultados_recientes=resultados,
            procesos_recientes=recientes_proc,
            conteo_por_proyecto=conteo,
        )

    def proyectos_con_tipo_resultado(
        self, usuario_id: str, tipo_resultado: str
    ) -> set[str]:
        return activos_api.proyectos_con_tipo_activo(usuario_id, tipo_resultado)


class _VerificadorActivoEnUso:
    def esta_en_uso(self, activo_id: str) -> bool:
        return procesos_api.activo_en_proceso_activo(activo_id)


class _LimitesUsuarioActivos:
    def obtener_limites(self, usuario_id: str) -> LimitesActivoUsuario:
        dto = admin_api.obtener_limites_efectivos(usuario_id)
        return LimitesActivoUsuario(
            max_tamano_mb=dto.max_tamano_mb,
            max_duracion_segundos=float(dto.max_duracion_segundos),
        )


class _LimitesProcesosUsuario:
    def max_procesos_simultaneos(self, usuario_id: str) -> int:
        return admin_api.obtener_limites_efectivos(usuario_id).max_procesos_simultaneos


@dataclass
class ContenedorGlobal:
    settings: Settings
    engine: Engine
    fabrica_sesiones: sessionmaker[Session]
    almacenamiento: AlmacenamientoPort
    almacenamiento_local: AlmacenamientoLocal | None
    bus: BusEventosPort
    reloj: RelojPort
    cliente_modelos: ClienteServidorModelos
    cliente_ollama: ClienteOllama
    cadena_llm: CadenaLLM


_contenedor_global: ContenedorGlobal | None = None


def obtener_contenedor_global() -> ContenedorGlobal:
    if _contenedor_global is None:
        raise RuntimeError("El contenedor global no ha sido inicializado.")
    return _contenedor_global


def _crear_almacenamiento(
    settings: Settings,
) -> tuple[AlmacenamientoPort, AlmacenamientoLocal | None]:
    if settings.STORAGE_BACKEND == "s3":
        return (
            AlmacenamientoS3(
                endpoint=settings.S3_ENDPOINT,
                public_endpoint=settings.S3_PUBLIC_ENDPOINT,
                region=settings.S3_REGION,
                bucket=settings.S3_BUCKET,
                access_key=settings.S3_ACCESS_KEY,
                secret_key=settings.S3_SECRET_KEY,
                force_path_style=settings.S3_FORCE_PATH_STYLE,
            ),
            None,
        )
    local = AlmacenamientoLocal(
        directorio_raiz=settings.STORAGE_LOCAL_DIR,
        url_base_publica=settings.STORAGE_PUBLIC_BASE_URL,
        secreto_firma=settings.JWT_SECRET,
    )
    return local, local


def inicializar_contenedor(
    settings: Settings | None = None,
    *,
    crear_tablas: bool = True,
    reloj: RelojPort | None = None,
    hasher: HasherContrasenaPort | None = None,
    tokens: ProveedorTokenPort | None = None,
    limitador: LimitadorIntentosPort | None = None,
    almacenamiento: AlmacenamientoPort | None = None,
    bus: BusEventosPort | None = None,
    cliente_modelos: ClienteServidorModelos | None = None,
    cliente_ollama: ClienteOllama | None = None,
    adaptadores_extra: dict[str, Any] | None = None,
) -> ContenedorGlobal:
    global _contenedor_global
    cfg = settings or obtener_settings()
    extras = dict(adaptadores_extra or {})

    cargar_modelos_orm()
    engine = crear_engine(cfg.DATABASE_URL)
    if crear_tablas:
        Base.metadata.create_all(bind=engine)
    fabrica = crear_fabrica_sesiones(engine)

    reloj_inst = reloj or RelojUtc()
    hasher_inst = hasher or HasherBcrypt()
    tokens_inst = tokens or ProveedorTokensJwt(
        secreto=cfg.JWT_SECRET, minutos_acceso=cfg.JWT_ACCESS_MINUTES
    )
    limitador_inst = limitador or LimitadorIntentosMemoria(
        max_intentos=cfg.MAX_INTENTOS_LOGIN,
        minutos_bloqueo=cfg.MINUTOS_BLOQUEO_LOGIN,
    )
    bus_inst = bus or BusEventosMemoria()

    alm_local: AlmacenamientoLocal | None = None
    if almacenamiento is not None:
        alm_inst = almacenamiento
        if isinstance(almacenamiento, AlmacenamientoLocal):
            alm_local = almacenamiento
    else:
        alm_inst, alm_local = _crear_almacenamiento(cfg)

    # IA controlada por .env: IA_PROVEEDOR decide el orden Ollama/Gemini (como en el diagramador).
    cli_modelos = cliente_modelos or ClienteServidorModelos(
        cfg.SERVIDOR_MODELOS_URL, timeout_largo=cfg.SERVIDOR_MODELOS_TIMEOUT
    )
    cli_ollama = cliente_ollama or ClienteOllama(
        cfg.OLLAMA_BASE_URL,
        modelo_defecto=cfg.OLLAMA_MODELO,
        timeout=cfg.OLLAMA_TIMEOUT,
        think=cfg.OLLAMA_THINK,
        num_ctx=cfg.OLLAMA_NUM_CTX,
        keep_alive=cfg.OLLAMA_KEEP_ALIVE,
    )
    cadena_llm = CadenaLLM(
        modo=cfg.IA_PROVEEDOR,
        ollama=cli_ollama,
        gemini=ClienteGemini(cfg.AI_API_KEY, cfg.AI_MODEL, timeout=cfg.AI_TIMEOUT),
    )

    # 1. Configurar módulos en orden de capas (de abajo hacia arriba)
    cuentas_cont.configurar(
        fabrica_sesiones=fabrica,
        hasher=hasher_inst,
        tokens=tokens_inst,
        reloj=reloj_inst,
        limitador=limitador_inst,
        bus=bus_inst,
        entorno=cfg.APP_ENV,
        cookie_segura=cfg.COOKIE_SECURE,
        dias_refresh=cfg.JWT_REFRESH_DAYS,
        correo=extras.get("correo"),
    )
    proyectos_cont.configurar(
        fabrica_sesiones=fabrica,
        reloj=reloj_inst,
        bus=bus_inst,
    )
    activos_cont.configurar(
        ffmpeg_path=cfg.FFMPEG_PATH or None,
        ffprobe_path=cfg.FFPROBE_PATH or None,
        medidor=extras.get("medidor_duracion"),
        fabrica_sesiones=fabrica,
        almacenamiento=alm_inst,
        reloj=reloj_inst,
        bus=bus_inst,
        recortador=extras.get("recortador"),
    )
    procesos_cont.configurar(
        fabrica_sesiones=fabrica,
        reloj=reloj_inst,
        bus=bus_inst,
    )
    karaoke_cont.configurar(
        ffmpeg_path=cfg.FFMPEG_PATH or None,
        cliente_ia=cli_modelos,
        separador=extras.get("separador"),
        transcriptor=extras.get("transcriptor"),
        renderizador=extras.get("renderizador_karaoke"),
        respaldo_separacion=cfg.IA_SEPARACION_RESPALDO,
    )
    facial_cont.configurar(
        ffmpeg_path=cfg.FFMPEG_PATH or None,
        fabrica_sesiones=fabrica,
        cliente_ia=cli_modelos,
        reloj=reloj_inst,
        bus=bus_inst,
        detector=extras.get("detector_rostros"),
        reemplazador=extras.get("reemplazador_rostros"),
        procesador_video=extras.get("procesador_video_facial"),
    )
    videoclip_cont.configurar(
        ffmpeg_path=cfg.FFMPEG_PATH or None,
        cliente_ia=cli_modelos,
        cadena_llm=cadena_llm,
        svd_habilitado=cfg.IA_SVD_HABILITADO,
        analizador=extras.get("analizador_audio"),
        guionista=extras.get("guionista"),
        generador_imagen=extras.get("generador_imagen"),
        animador_svd=extras.get("animador_svd"),
        compositor=extras.get("compositor_videoclip"),
    )
    asistente_cont.configurar(
        fabrica_sesiones=fabrica,
        cadena_llm=cadena_llm,
        reloj=reloj_inst,
        llm=extras.get("llm_asistente"),
    )
    admin_cont.configurar(
        fabrica_sesiones=fabrica,
        cliente_modelos=cli_modelos,
        cliente_ollama=cli_ollama,
        reloj=reloj_inst,
        bus=bus_inst,
        monitor_ia=extras.get("monitor_ia"),
    )

    notificaciones_cont.configurar(
        fabrica_sesiones=fabrica,
        reloj=reloj_inst,
        push_habilitado=cfg.PUSH_HABILITADO,
        vapid_publica=cfg.VAPID_PUBLIC_KEY,
        vapid_privada=cfg.VAPID_PRIVATE_KEY,
        vapid_contacto=cfg.VAPID_SUBJECT,
        fcm_credenciales=cfg.FCM_CREDENCIALES_JSON,
        canales=extras.get("canales_push"),
    )

    # 2. Conectar puertos DIP entre capas (cero dependencias hacia arriba)
    cuentas_cont.establecer_limpiador(_LimpiadorDatosUsuario())
    proyectos_cont.establecer_adaptadores(
        metricas=_MetricasDashboard(),
        limpiador=_LimpiadorProyecto(),
        duplicador=_DuplicadorReferenciasProyecto(),
    )
    activos_cont.establecer_adaptadores(
        verificador_uso=_VerificadorActivoEnUso(),
        limites=_LimitesUsuarioActivos(),
    )
    procesos_cont.establecer_limites(_LimitesProcesosUsuario())
    procesos_cont.establecer_disponibilidad_ia(
        extras.get("disponibilidad_ia") or DisponibilidadServidorModelos(cli_modelos)
    )

    # 3. Registrar flujos creativos en RegistroFlujos (Regla 7 · OCP)
    for flujo in [
        *karaoke_api.obtener_flujos_registrables(),
        *facial_api.obtener_flujos_registrables(),
        *videoclip_api.obtener_flujos_registrables(),
    ]:
        procesos_api.registrar_flujo(flujo)

    # 4. Suscribir auditoría automática a todos los eventos sensibles (RF-74)
    def _auditar(evento: EventoDominio) -> None:
        admin_api.registrar_evento_auditoria(evento)

    bus_inst.suscribir("*", _auditar)

    # 4b. Avisos en la app y push (NRF-01..03): cada evento relevante crea su aviso y entregas
    for nombre_evento in notificaciones_api.EVENTOS_CON_AVISO:
        bus_inst.suscribir(nombre_evento, notificaciones_api.registrar_desde_evento)

    # 5. Configurar resolutor de usuario autenticado para FastAPI Depends
    def _resolver_usuario(token: str) -> UsuarioAutenticado:
        dto = cuentas_api.validar_token_acceso(token)
        return UsuarioAutenticado(
            id=dto.id,
            correo=dto.correo,
            nombre=dto.nombre,
            rol=dto.rol,
            activo=dto.activo,
        )

    configurar_resolutor_usuario(_resolver_usuario)

    _contenedor_global = ContenedorGlobal(
        settings=cfg,
        engine=engine,
        fabrica_sesiones=fabrica,
        almacenamiento=alm_inst,
        almacenamiento_local=alm_local,
        bus=bus_inst,
        reloj=reloj_inst,
        cliente_modelos=cli_modelos,
        cliente_ollama=cli_ollama,
        cadena_llm=cadena_llm,
    )
    return _contenedor_global
