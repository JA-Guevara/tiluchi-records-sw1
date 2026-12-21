"""NRF-01..09: avisos en la app, dispositivos push, outbox, reintentos y preferencias."""

from __future__ import annotations

from tests.conftest import registrar_y_autenticar, subir_activo_completo
from tests.falsos.adaptadores import construir_wav_prueba
from tiluchi.notificaciones import api as notificaciones_api
from tiluchi.notificaciones.domain.entidades import ResultadoEnvio
from tiluchi.worker import ejecutar_ciclo_unico

ENDPOINT = "https://fcm.googleapis.com/fcm/send/abc123-navegador-de-prueba"
SUSCRIPCION_WEB = {
    "canal": "WEB_PUSH",
    "destino": ENDPOINT,
    "p256dh": "BElave-publica-del-navegador",
    "auth": "secreto-auth",
    "plataforma": "web",
    "nombre": "Chrome en Windows",
}
TOKEN_FCM = {"canal": "FCM", "destino": "token-fcm-del-celular-123456", "plataforma": "android"}


def _lanzar_separacion(c, h) -> tuple[str, str]:
    p = c.post("/api/v1/proyectos", headers=h, json={"titulo": "Push"}).json()
    a = subir_activo_completo(
        c, h, p["id"], tipo="ORIGINAL_AUDIO", nombre_archivo="tema.wav",
        tipo_mime="audio/wav", contenido=construir_wav_prueba(2.0),
    )
    job = c.post(
        f"/api/v1/proyectos/{p['id']}/karaoke/separar",
        headers=h, json={"audio_activo_id": a["id"], "calidad_separacion": "alta"},
    ).json()["proceso_id"]
    return p["id"], job


def test_configuracion_registro_y_aviso_de_prueba(entorno):
    c = entorno.client
    h, _ = registrar_y_autenticar(c, correo="push@tiluchi.com")
    cfg = c.get("/api/v1/notificaciones/push/configuracion", headers=h).json()
    assert cfg["canales_activos"] == ["FCM", "WEB_PUSH"]

    web = c.post("/api/v1/notificaciones/dispositivos", headers=h, json=SUSCRIPCION_WEB)
    assert web.status_code == 201, web.text
    assert c.post("/api/v1/notificaciones/dispositivos", headers=h, json=TOKEN_FCM).status_code == 201
    # Registrar otra vez el mismo navegador no lo duplica
    assert c.post("/api/v1/notificaciones/dispositivos", headers=h, json=SUSCRIPCION_WEB).status_code == 201
    assert len(c.get("/api/v1/notificaciones/dispositivos", headers=h).json()) == 2

    assert c.post("/api/v1/notificaciones/prueba", headers=h).json() == {"dispositivos": 2}
    assert notificaciones_api.despachar_pendientes() == 2
    assert notificaciones_api.despachar_pendientes() == 0  # no se reenvía
    assert len(entorno.push_web.enviados) == 1 and len(entorno.push_fcm.enviados) == 1
    _, mensaje = entorno.push_fcm.enviados[0]
    assert mensaje.titulo == "Notificaciones activadas" and mensaje.enlace == "/perfil"
    assert c.get("/api/v1/notificaciones/no-leidas/cantidad", headers=h).json() == {"cantidad": 1}


def test_proceso_terminado_genera_aviso_y_push_con_enlace(entorno):
    c = entorno.client
    h, _ = registrar_y_autenticar(c, correo="fin@tiluchi.com")
    c.post("/api/v1/notificaciones/dispositivos", headers=h, json=TOKEN_FCM)
    proyecto, job = _lanzar_separacion(c, h)
    assert ejecutar_ciclo_unico()

    aviso = c.get("/api/v1/notificaciones", headers=h).json()[0]
    assert aviso["tipo"] == "PROCESO_COMPLETADO" and aviso["estado"] == "COMPLETED"
    assert aviso["proceso_id"] == job and aviso["proyecto_id"] == proyecto
    assert aviso["titulo"] == "Terminó: Separación de voz"
    assert aviso["enlace"] == f"/proyectos/{proyecto}/procesos?proceso={job}"

    assert notificaciones_api.despachar_pendientes() == 1
    dispositivo, mensaje = entorno.push_fcm.enviados[0]
    assert dispositivo.destino == TOKEN_FCM["destino"] and mensaje.enlace == aviso["enlace"]
    assert entorno.push_web.enviados == []  # sin navegador registrado

    assert c.post("/api/v1/notificaciones/leer-todas", headers=h).json() == {"marcados": 1}
    assert c.get("/api/v1/notificaciones/no-leidas/cantidad", headers=h).json() == {"cantidad": 0}


def test_cancelar_solo_va_a_la_bandeja_y_preferencias_silencian(entorno):
    c = entorno.client
    h, _ = registrar_y_autenticar(c, correo="pref@tiluchi.com")
    c.post("/api/v1/notificaciones/dispositivos", headers=h, json=TOKEN_FCM)
    _, job = _lanzar_separacion(c, h)
    assert c.post(f"/api/v1/procesos/{job}/cancelar", headers=h).status_code == 200
    avisos = c.get("/api/v1/notificaciones", headers=h).json()
    assert [a["tipo"] for a in avisos] == ["PROCESO_CANCELADO"]
    assert notificaciones_api.despachar_pendientes() == 0

    pref = c.put(
        "/api/v1/notificaciones/preferencias",
        headers=h,
        json={"push_habilitado": True, "tipos_silenciados": ["PROCESO_COMPLETADO"]},
    )
    assert pref.status_code == 200 and pref.json()["tipos_silenciados"] == ["PROCESO_COMPLETADO"]
    assert len(pref.json()["tipos_disponibles"]) == 4
    _lanzar_separacion(c, h)
    assert ejecutar_ciclo_unico()
    assert any(a["tipo"] == "PROCESO_COMPLETADO" for a in c.get("/api/v1/notificaciones", headers=h).json())
    assert notificaciones_api.despachar_pendientes() == 0  # aviso guardado, pero sin push

    malo = c.put(
        "/api/v1/notificaciones/preferencias",
        headers=h,
        json={"push_habilitado": True, "tipos_silenciados": ["PRUEBA"]},
    )
    assert malo.status_code == 422


def test_dispositivo_vencido_se_desactiva_y_error_temporal_se_reintenta(entorno):
    c = entorno.client
    h, _ = registrar_y_autenticar(c, correo="reintento@tiluchi.com")
    c.post("/api/v1/notificaciones/dispositivos", headers=h, json=SUSCRIPCION_WEB)
    c.post("/api/v1/notificaciones/dispositivos", headers=h, json=TOKEN_FCM)

    entorno.push_web.respuestas = [ResultadoEnvio(ok=False, dispositivo_invalido=True, error="410")]
    entorno.push_fcm.respuestas = [ResultadoEnvio(ok=False, reintentable=True, error="503")] * 3
    c.post("/api/v1/notificaciones/prueba", headers=h)
    assert notificaciones_api.despachar_pendientes() == 0
    dispositivos = c.get("/api/v1/notificaciones/dispositivos", headers=h).json()
    assert [d["canal"] for d in dispositivos] == ["FCM"]  # el navegador vencido quedó fuera

    # Todavía no toca reintentar
    assert notificaciones_api.despachar_pendientes() == 0 and len(entorno.push_fcm.enviados) == 1
    for espera in ({"seconds": 31}, {"minutes": 3}):
        entorno.reloj.avanzar(**espera)
        notificaciones_api.despachar_pendientes()
    assert len(entorno.push_fcm.enviados) == 3  # tres intentos y se rinde
    entorno.reloj.avanzar(hours=1)
    assert notificaciones_api.despachar_pendientes() == 0 and len(entorno.push_fcm.enviados) == 3


def test_aislamiento_validaciones_y_canal_apagado(entorno):
    c = entorno.client
    h, _ = registrar_y_autenticar(c, correo="duena@tiluchi.com")
    otro, _ = registrar_y_autenticar(c, correo="ajeno@tiluchi.com")
    d = c.post("/api/v1/notificaciones/dispositivos", headers=h, json=TOKEN_FCM).json()
    assert c.delete(f"/api/v1/notificaciones/dispositivos/{d['id']}", headers=otro).status_code == 404
    assert c.get("/api/v1/notificaciones/dispositivos", headers=otro).json() == []

    incompleta = {**SUSCRIPCION_WEB, "auth": None}
    assert c.post("/api/v1/notificaciones/dispositivos", headers=h, json=incompleta).status_code == 422
    insegura = {**SUSCRIPCION_WEB, "destino": "http://push.inseguro.test/abc123"}
    assert c.post("/api/v1/notificaciones/dispositivos", headers=h, json=insegura).status_code == 422

    entorno.push_web.encendido = False
    assert c.get("/api/v1/notificaciones/push/configuracion", headers=h).json() == {
        "canales_activos": ["FCM"],
        "clave_publica_web_push": None,
    }
    assert c.post("/api/v1/notificaciones/dispositivos", headers=h, json=SUSCRIPCION_WEB).status_code == 503

    baja = c.post("/api/v1/notificaciones/dispositivos/baja", headers=h, json={"destino": TOKEN_FCM["destino"]})
    assert baja.status_code == 204
    assert c.get("/api/v1/notificaciones/dispositivos", headers=h).json() == []
    assert c.get("/salud").json()["push"] == {"WEB_PUSH": False, "FCM": True}


def test_eliminar_cuenta_borra_avisos_y_dispositivos(entorno):
    c = entorno.client
    h, _ = registrar_y_autenticar(c, correo="borrar@tiluchi.com")
    c.post("/api/v1/notificaciones/dispositivos", headers=h, json=TOKEN_FCM)
    c.post("/api/v1/notificaciones/prueba", headers=h)
    r = c.request(
        "DELETE", "/api/v1/usuarios/me", headers=h,
        json={"contrasena_actual": "Tiluchi2026", "confirmar": True},
    )
    assert r.status_code in (200, 204), r.text
    h2, _ = registrar_y_autenticar(c, correo="borrar@tiluchi.com")
    assert c.get("/api/v1/notificaciones?solo_no_leidas=false", headers=h2).json() == []
    # La entrega pendiente desapareció con su aviso: nada que enviar
    assert notificaciones_api.despachar_pendientes() == 0
