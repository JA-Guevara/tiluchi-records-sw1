"""El worker es automático: con la IA local apagada no toma procesos de GPU ni gasta intentos."""

from __future__ import annotations

from tests.conftest import registrar_y_autenticar, subir_activo_completo
from tests.falsos.adaptadores import construir_wav_prueba
from tiluchi.worker import ejecutar_ciclo_unico


def test_procesos_de_gpu_esperan_a_la_ia_local_y_arrancan_solos(entorno) -> None:
    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="espera-ia@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Espera IA"}).json()
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="tema.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(2.0),
        duracion_segundos=2.0,
    )

    entorno.disponibilidad_ia.encendida = False
    resp = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke/separar",
        headers=headers,
        json={"audio_activo_id": audio["id"], "calidad_separacion": "rapida"},
    )
    assert resp.status_code == 201, resp.text
    proc_id = resp.json().get("proceso_id") or resp.json().get("id")

    assert ejecutar_ciclo_unico() is False
    det = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert det["estado"] == "PENDING"
    assert det.get("intentos", 0) == 0

    cola = c.get("/api/v1/cola/estado", headers=headers).json()
    assert cola["ia_disponible"] is False
    assert "apagada" in cola["detalle"]

    entorno.disponibilidad_ia.encendida = True
    assert ejecutar_ciclo_unico() is True
    det = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert det["estado"] == "COMPLETED"


def test_salud_informa_el_modo_de_ia(entorno) -> None:
    datos = entorno.client.get("/salud").json()
    assert datos["ia"]["configurado"] == "auto"
    assert "servidor_modelos_disponible" in datos["ia"]


def test_modelo_no_instalado_falla_sin_reintentar(entorno) -> None:
    from tiluchi.shared.domain.errores import ServiceUnavailableError

    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="sin-modelo@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Sin modelo"}).json()
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="tema.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(2.0),
        duracion_segundos=2.0,
    )

    def sin_modelo(*_args, **_kwargs):
        raise ServiceUnavailableError("Modelo no instalado", code="AI_MODEL_UNAVAILABLE")

    entorno.separador.separar = sin_modelo
    resp = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke/separar",
        headers=headers,
        json={"audio_activo_id": audio["id"], "calidad_separacion": "rapida"},
    )
    proc_id = resp.json().get("proceso_id") or resp.json().get("id")
    assert ejecutar_ciclo_unico() is True
    det = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert det["estado"] == "FAILED"
    assert ejecutar_ciclo_unico() is False
