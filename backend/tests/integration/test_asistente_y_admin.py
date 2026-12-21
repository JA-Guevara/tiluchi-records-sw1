"""Pruebas de integración: asistente_creativo (RF-65–RF-68) y administracion (RF-71–RF-74)."""

from __future__ import annotations

from tests.conftest import EntornoPrueba, registrar_y_autenticar, subir_activo_completo
from tests.falsos.adaptadores import construir_wav_prueba


def test_asistente_creativo_chat_stream_historial_ideas_y_publicacion(
    entorno: EntornoPrueba,
) -> None:
    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="creativo@tiluchi.com")
    proy = c.post(
        "/api/v1/proyectos",
        headers=headers,
        json={"titulo": "Cumbia Galáctica", "descripcion": "Fusión tropical con sintetizadores"},
    ).json()

    # RF-65 + RF-68: Chat normal persistido por proyecto
    msg = c.post(
        "/api/v1/asistente/mensajes",
        headers=headers,
        json={
            "proyecto_id": proy["id"],
            "mensaje": "¿Qué paleta de colores queda bien para un videoclip nocturno?",
            "stream": False,
        },
    )
    assert msg.status_code == 200
    conv_id = msg.json()["conversacion_id"]
    assert msg.json()["proveedor"] == "ollama"

    # RF-65: Chat en streaming SSE sobre la misma conversación
    stream = c.post(
        "/api/v1/asistente/mensajes",
        headers=headers,
        json={
            "proyecto_id": proy["id"],
            "conversacion_id": conv_id,
            "mensaje": "Dame 3 tips rápidos más",
            "stream": True,
        },
    )
    assert stream.status_code == 200
    assert "event: inicio" in stream.text
    assert "event: token" in stream.text
    assert "event: fin" in stream.text

    # RF-68: Consultar historial guardado (4 mensajes: 2 del usuario + 2 del asistente)
    hist = c.get(f"/api/v1/asistente/conversaciones/{conv_id}", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["mensajes"]) == 4

    convs = c.get(
        f"/api/v1/proyectos/{proy['id']}/asistente/conversaciones", headers=headers
    )
    assert convs.status_code == 200
    assert len(convs.json()) == 1

    # RF-66: Ideas estructuradas listas para el guion
    ideas = c.post(
        f"/api/v1/proyectos/{proy['id']}/asistente/ideas-guion",
        headers=headers,
        json={"tematica": "Fiesta en la playa con luces neón", "estilo_visual": "neon"},
    )
    assert ideas.status_code == 200
    assert len(ideas.json()["escenas"]) >= 2

    # RF-67: Sugerencia de título, descripción y etiquetas para publicar
    pub = c.post(
        f"/api/v1/proyectos/{proy['id']}/asistente/publicacion",
        headers=headers,
        json={"plataforma": "youtube", "genero_musical": "cumbia"},
    )
    assert pub.status_code == 200
    assert pub.json()["titulo"]
    assert len(pub.json()["etiquetas"]) >= 2


def test_asistente_evita_ollama_cuando_gpu_esta_ocupada_y_worker_recupera_abandonados(
    entorno: EntornoPrueba,
) -> None:
    from tiluchi.orquestacion_procesos import api as procesos_api
    from tiluchi.orquestacion_procesos.contenedor import obtener_estado

    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="gpucheck@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "GPU Guard"}).json()
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="pista.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(2.0),
        duracion_segundos=2.0,
    )
    proc = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke/separar",
        headers=headers,
        json={"audio_activo_id": audio["id"]},
    ).json()

    # Simular que el worker tomó el proceso GPU y quedó en PROCESSING
    reclamado = obtener_estado().procesos.reclamar_siguiente_pendiente(entorno.reloj.ahora())
    assert reclamado is not None and reclamado.id == proc["proceso_id"]
    assert procesos_api.hay_proceso_gpu_activo() is True

    # El asistente detecta GPU ocupada y deriva al respaldo (permitir_ollama=False -> gemini)
    msg = c.post(
        "/api/v1/asistente/mensajes",
        headers=headers,
        json={"proyecto_id": proy["id"], "mensaje": "Hola mientras procesa la GPU"},
    )
    assert msg.status_code == 200
    assert msg.json()["gpu_ocupada"] is True
    assert msg.json()["proveedor"] == "gemini"
    assert entorno.llm.ultimos_permitir_ollama[-1] is False

    # RNF-02: tras avanzar 30 min sin actividad, recuperar_procesos_abandonados lo devuelve a PENDING
    entorno.reloj.avanzar(minutes=30)
    recuperados = procesos_api.recuperar_procesos_abandonados(minutos_inactivo=20)
    assert recuperados == 1
    assert procesos_api.hay_proceso_gpu_activo() is False
    det = c.get(f"/api/v1/procesos/{proc['proceso_id']}", headers=headers).json()
    assert det["estado"] == "PENDING"


def test_administracion_usuarios_limites_dinamicos_estado_sistema_y_auditoria(
    entorno: EntornoPrueba,
) -> None:
    c = entorno.client
    h_admin, _ = registrar_y_autenticar(c, correo="admin@tiluchi.com", es_admin=True)
    h_user, u_user = registrar_y_autenticar(c, correo="user@tiluchi.com", es_admin=False)

    # Un usuario normal recibe 403 en rutas /admin
    assert c.get("/api/v1/admin/usuarios", headers=h_user).status_code == 403

    # RF-71: Listar usuarios
    usuarios = c.get("/api/v1/admin/usuarios", headers=h_admin)
    assert usuarios.status_code == 200
    assert usuarios.json()["total"] == 2

    # RF-72: Estado de sistema (IA local + modelos + Ollama + cola) y salud pública
    salud = c.get("/salud")
    assert salud.status_code == 200
    assert salud.json()["estado"] == "ok"

    sys_est = c.get("/api/v1/admin/sistema/estado", headers=h_admin)
    assert sys_est.status_code == 200
    assert sys_est.json()["servidor_modelos"]["disponible"] is True
    assert sys_est.json()["ollama"]["disponible"] is True

    # RF-73: Configurar límite de 1 proceso simultáneo para el usuario y verificar aplicación
    lim = c.patch(
        f"/api/v1/admin/limites/{u_user['id']}",
        headers=h_admin,
        json={
            "max_tamano_mb": 10,
            "max_duracion_segundos": 300,
            "max_procesos_simultaneos": 1,
        },
    )
    assert lim.status_code == 200
    assert lim.json()["max_procesos_simultaneos"] == 1

    proy = c.post("/api/v1/proyectos", headers=h_user, json={"titulo": "Con Límite"}).json()
    audio = subir_activo_completo(
        c,
        h_user,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="pista.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(2.0),
        duracion_segundos=2.0,
    )
    p1 = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke/separar",
        headers=h_user,
        json={"audio_activo_id": audio["id"]},
    )
    assert p1.status_code == 201
    p2 = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke/separar",
        headers=h_user,
        json={"audio_activo_id": audio["id"]},
    )
    assert p2.status_code == 429
    assert p2.json()["codigo"] == "CONCURRENT_JOBS_LIMIT"

    # RF-71: Bloquear usuario impide que siga usando su token
    bloq = c.patch(
        f"/api/v1/admin/usuarios/{u_user['id']}/estado",
        headers=h_admin,
        json={"activo": False},
    )
    assert bloq.status_code == 200
    assert bloq.json()["activo"] is False
    assert c.get("/api/v1/usuarios/me", headers=h_user).status_code == 403

    # RF-74: Bitácora de auditoría registró los eventos sensibles
    aud = c.get("/api/v1/admin/auditoria", headers=h_admin)
    assert aud.status_code == 200
    eventos = {item["evento"] for item in aud.json()["items"]}
    assert "cuentas.usuario_registrado" in eventos
    assert "admin.limites_actualizados" in eventos
    assert "admin.usuario_bloqueado" in eventos


def test_asistente_stream_recupera_con_respaldo_si_primer_proveedor_falla_en_vuelo(
    entorno: EntornoPrueba, monkeypatch
) -> None:
    from tiluchi.shared.domain.errores import ServiceUnavailableError

    def _responder_fb(mensajes, *, permitir_ollama=True, formato_json=False):
        return ("Respuesta de respaldo segura.", "gemini")

    def _stream_roto(mensajes, *, permitir_ollama=True):
        async def generador_roto():
            if False:
                yield ""
            raise ServiceUnavailableError("Ollama cayó durante stream", code="LLM_UNAVAILABLE")

        return generador_roto(), "ollama"

    monkeypatch.setattr(entorno.llm, "responder", _responder_fb)
    monkeypatch.setattr(entorno.llm, "responder_stream", _stream_roto)
    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="streamfb@tiluchi.com")
    r = c.post(
        "/api/v1/asistente/mensajes",
        headers=headers,
        json={"mensaje": "¿Por qué falló?", "stream": True},
    )
    assert r.status_code == 200
    assert "event: token" in r.text
    assert "Respuesta de respaldo segura." in r.text
    assert '"proveedor": "gemini"' in r.text
