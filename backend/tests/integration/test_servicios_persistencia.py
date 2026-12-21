"""Integracion real de casos de uso, SQL y almacenamiento sin transporte HTTP."""

from datetime import timedelta

import pytest

from tests.falsos.adaptadores import DisponibilidadIAFalsa, SeparadorVozFalso, construir_wav_prueba
from tiluchi.activos_multimedia.contenedor import servicio_subir_activo
from tiluchi.config.contenedor import inicializar_contenedor
from tiluchi.config.settings import Settings
from tiluchi.cuentas_acceso.contenedor import servicio_registrar_usuario
from tiluchi.notificaciones import api as notificaciones_api
from tiluchi.notificaciones.contenedor import servicio_bandeja_avisos
from tiluchi.orquestacion_procesos.contenedor import obtener_estado, servicio_crear_proceso
from tiluchi.proyectos_estudio.contenedor import servicio_gestionar_proyectos
from tiluchi.shared.domain.enums import JobStatus
from tiluchi.shared.domain.errores import NotFoundError, ValidationError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario
from tiluchi.worker import ejecutar_ciclo_unico


@pytest.fixture
def entorno_sql(tmp_path):
    if not resolver_binario("ffprobe"):
        pytest.skip("FFprobe ausente")
    cfg = Settings(
        _env_file=None,
        APP_ENV="test",
        JWT_SECRET="secret-only-for-isolated-tests-123456789",
        DATABASE_URL=f"sqlite:///{tmp_path / 'prueba.db'}",
        STORAGE_LOCAL_DIR=str(tmp_path / "archivos"),
    )
    global_ = inicializar_contenedor(cfg, adaptadores_extra={"separador": SeparadorVozFalso(), "disponibilidad_ia": DisponibilidadIAFalsa()})
    u = (
        servicio_registrar_usuario()
        .ejecutar(correo="artista@tiluchi.com", contrasena="Tiluchi2026", nombre="Artista")
        .usuario
    )
    p = servicio_gestionar_proyectos().crear(usuario_id=u.id, titulo="Prueba SQL")
    yield global_, u, p
    global_.engine.dispose()


def subir(entorno, contenido, declarada=1):
    g, u, p = entorno
    s = servicio_subir_activo()
    a = s.solicitar(
        proyecto_id=p.id,
        usuario_id=u.id,
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="tema.wav",
        tipo_mime="audio/wav",
        duracion_segundos=declarada,
    ).activo
    g.almacenamiento.guardar_bytes(a.clave_objeto, contenido, "audio/wav")
    return s.confirmar(activo_id=a.id, usuario_id=u.id, duracion_segundos=declarada)


def test_rf20_confirmacion_usa_duracion_medida(entorno_sql):
    a = subir(entorno_sql, construir_wav_prueba(2.5), declarada=0.1)
    assert a.duracion_segundos == pytest.approx(2.5)


def test_rf20_rechazo_contenido_invalido(entorno_sql):
    with pytest.raises(ValidationError) as exc:
        subir(entorno_sql, b"archivo corrupto")
    assert exc.value.code == "INVALID_MEDIA_CONTENT"


def test_rf64_persistencia_y_aislamiento(entorno_sql):
    g, u, p = entorno_sql
    a = subir(entorno_sql, construir_wav_prueba(2))
    servicio_crear_proceso().ejecutar(
        proyecto_id=p.id,
        usuario_id=u.id,
        tipo="AUDIO_SEPARATION",
        entrada={"audio_activo_id": a.id, "calidad_separacion": "alta"},
    )
    assert ejecutar_ciclo_unico()
    s = servicio_bandeja_avisos()
    avisos = s.listar(u.id, 50, True)
    assert len(avisos) == 1 and avisos[0].estado_proceso == JobStatus.COMPLETED.value
    assert s.listar("otro", 50, True) == []
    with pytest.raises(NotFoundError):
        s.marcar_leido(avisos[0].id, "otro")
    s.marcar_leido(avisos[0].id, u.id)
    assert s.listar(u.id, 50, True) == []
    assert s.listar(u.id, 50, False)[0].leido_en is not None
    # Un nuevo repositorio sobre la misma BD conserva el aviso, sin depender de SSE.
    from tiluchi.notificaciones.infrastructure.repositorios import RepositorioAvisosSql

    assert len(RepositorioAvisosSql(g.fabrica_sesiones).listar(u.id, 50, False)) == 1
    notificaciones_api.eliminar_avisos_de_proyecto(p.id)
    assert s.listar(u.id, 50, False) == []


def test_rnf02_recuperacion_sqlite(entorno_sql):
    g, u, p = entorno_sql
    a = subir(entorno_sql, construir_wav_prueba(2))
    servicio_crear_proceso().ejecutar(
        proyecto_id=p.id,
        usuario_id=u.id,
        tipo="AUDIO_SEPARATION",
        entrada={"audio_activo_id": a.id, "calidad_separacion": "alta"},
    )
    repo = obtener_estado().procesos
    anterior = g.reloj.ahora() - timedelta(hours=1)
    proc = repo.reclamar_siguiente_pendiente(anterior)
    assert proc.estado == JobStatus.PROCESSING
    assert repo.recuperar_abandonados(g.reloj.ahora() - timedelta(minutes=20), g.reloj.ahora()) == 1
    assert repo.buscar_por_id(proc.id).estado == JobStatus.PENDING


def test_rnf02_heartbeat_protege_proceso_activo(entorno_sql):
    g, u, p = entorno_sql
    a = subir(entorno_sql, construir_wav_prueba(2))
    servicio_crear_proceso().ejecutar(
        proyecto_id=p.id,
        usuario_id=u.id,
        tipo="AUDIO_SEPARATION",
        entrada={"audio_activo_id": a.id, "calidad_separacion": "alta"},
    )
    repo = obtener_estado().procesos
    ahora = g.reloj.ahora()
    proc = repo.reclamar_siguiente_pendiente(ahora - timedelta(hours=1))
    repo.registrar_heartbeat(proc.id, ahora)
    assert repo.recuperar_abandonados(ahora - timedelta(minutes=20), ahora) == 0
    assert repo.buscar_por_id(proc.id).estado == JobStatus.PROCESSING
