"""Reglas puras de avisos y adaptadores de canal sin salir a internet."""

from __future__ import annotations

import base64
import json
from datetime import datetime, timezone

from tiluchi.notificaciones.domain.entidades import (
    CanalPush,
    Dispositivo,
    MensajePush,
    Preferencias,
    TipoAviso,
)
from tiluchi.notificaciones.domain.reglas import (
    construir_aviso,
    debe_enviar_push,
    planificar_entregas,
    siguiente_intento,
)
from tiluchi.notificaciones.infrastructure.canal_fcm import CanalFCM, interpretar_respuesta_fcm
from tiluchi.notificaciones.infrastructure.generar_claves_vapid import (
    escribir_en_env,
    nuevas_claves,
)
from tiluchi.shared.domain.eventos import EventoDominio

AHORA = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


def _b64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def test_evento_de_proceso_y_de_administracion_se_traducen_al_dueno_correcto():
    fallo = construir_aviso(
        EventoDominio(
            nombre="procesos.fallido",
            usuario_id="u1",
            recurso_tipo="proceso",
            recurso_id="j1",
            datos={"proyecto_id": "p1", "tipo": "FACE_SWAP", "mensaje_error": "Sin rostro."},
        ),
        AHORA,
    )
    assert fallo is not None and fallo.tipo == TipoAviso.PROCESO_FALLIDO
    assert fallo.titulo == "Falló: Reemplazo facial" and fallo.cuerpo == "Sin rostro."
    assert fallo.enlace == "/proyectos/p1/procesos?proceso=j1"

    bloqueo = construir_aviso(
        EventoDominio(nombre="admin.usuario_bloqueado", usuario_id="admin", recurso_tipo="usuario", recurso_id="u9"),
        AHORA,
    )
    assert bloqueo is not None and bloqueo.usuario_id == "u9" and bloqueo.enlace is None
    assert construir_aviso(EventoDominio(nombre="cuentas.sesion_iniciada", usuario_id="u1"), AHORA) is None


def test_preferencias_reintentos_y_planificacion():
    pref = Preferencias("u1", tipos_silenciados=frozenset({TipoAviso.PROCESO_COMPLETADO}))
    assert not debe_enviar_push(TipoAviso.PROCESO_COMPLETADO, pref)
    assert debe_enviar_push(TipoAviso.PROCESO_FALLIDO, pref)
    assert not debe_enviar_push(TipoAviso.PROCESO_CANCELADO, Preferencias("u1"))
    assert debe_enviar_push(TipoAviso.PRUEBA, Preferencias("u1", push_habilitado=False))
    assert siguiente_intento(1, AHORA) is not None and siguiente_intento(3, AHORA) is None

    aviso = construir_aviso(
        EventoDominio(nombre="procesos.completado", usuario_id="u1", recurso_tipo="proceso", recurso_id="j"),
        AHORA,
    )
    assert aviso is not None
    dispositivos = [
        Dispositivo("d1", "u1", CanalPush.WEB_PUSH, "https://push/a", AHORA),
        Dispositivo("d2", "u1", CanalPush.FCM, "token", AHORA),
        Dispositivo("d3", "u1", CanalPush.FCM, "viejo", AHORA, activo=False),
    ]
    entregas = planificar_entregas(aviso, Preferencias("u1"), dispositivos, {CanalPush.FCM}, AHORA)
    assert [e.dispositivo_id for e in entregas] == ["d2"]


def test_respuestas_de_fcm_se_clasifican():
    assert interpretar_respuesta_fcm(200, "{}").ok
    no_registrado = json.dumps(
        {"error": {"code": 404, "message": "Requested entity was not found.",
                   "details": [{"errorCode": "UNREGISTERED"}]}}
    )
    assert interpretar_respuesta_fcm(404, no_registrado).dispositivo_invalido
    token_malo = json.dumps(
        {"error": {"message": "The registration token is not a valid FCM registration token"}}
    )
    assert interpretar_respuesta_fcm(400, token_malo).dispositivo_invalido
    assert interpretar_respuesta_fcm(503, "caído").reintentable
    otro = interpretar_respuesta_fcm(400, json.dumps({"error": {"message": "Invalid JSON payload"}}))
    assert not otro.ok and not otro.reintentable and not otro.dispositivo_invalido


def test_fcm_sin_archivo_queda_apagado_y_arma_el_mensaje_para_android(tmp_path):
    assert not CanalFCM(str(tmp_path / "no-existe.json")).habilitado()
    mensaje = MensajePush("a1", TipoAviso.REVISION_PENDIENTE, "Para revisar: Karaoke", "Revisa la letra", "/x", True, "p9")
    cuerpo = CanalFCM("").construir_mensaje("tok", mensaje)["message"]
    assert cuerpo["token"] == "tok" and cuerpo["android"]["priority"] == "HIGH"
    assert cuerpo["data"] == {"aviso_id": "a1", "tipo": "REVISION_PENDIENTE", "enlace": "/x", "proceso_id": "p9"}


def test_claves_vapid_validas_firman_y_cifran_sin_salir_a_internet(tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from py_vapid import Vapid
    from pywebpush import WebPusher

    privada, publica = nuevas_claves()
    assert len(_b64(privada)) == 32 and len(_b64(publica)) == 65

    firmador = Vapid.from_string(private_key=privada)
    cabeceras = firmador.sign({"sub": "mailto:avisos@tiluchirecords.local", "aud": "https://fcm.googleapis.com"})
    assert "vapid" in cabeceras["Authorization"]

    # Suscripción simulada de un navegador: se cifra el aviso como lo haría el envío real
    navegador = ec.generate_private_key(ec.SECP256R1())
    p256dh = base64.urlsafe_b64encode(
        navegador.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
        )
    ).rstrip(b"=").decode()
    sub = {"endpoint": "https://push.example/abc", "keys": {"p256dh": p256dh, "auth": "c2VjcmV0b2F1dGgxMjM0NQ"}}
    cifrado = WebPusher(sub).encode(json.dumps({"titulo": "hola"}).encode(), content_encoding="aes128gcm")
    assert cifrado["body"]

    env = tmp_path / ".env"
    env.write_text("APP_ENV=development\n", encoding="utf-8")
    assert escribir_en_env(env) is True
    primero = env.read_text(encoding="utf-8")
    assert "VAPID_PRIVATE_KEY=" in primero and "APP_ENV=development" in primero
    assert escribir_en_env(env) is False and env.read_text(encoding="utf-8") == primero
