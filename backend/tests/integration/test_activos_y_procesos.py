"""Pruebas de integración: activos_multimedia (RF-16–RF-23) y orquestacion_procesos (RF-57–RF-64)."""

from __future__ import annotations

from tests.conftest import EntornoPrueba, registrar_y_autenticar, subir_activo_completo
from tests.falsos.adaptadores import construir_wav_prueba
from tiluchi.worker import ejecutar_ciclo_unico


def test_activos_validacion_subida_vista_inline_recorte_wav_y_limpieza_huerfanos(
    entorno: EntornoPrueba,
) -> None:
    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="media@tiluchi.com", es_admin=True)
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Media Lab"}).json()

    # RF-20: Confirmar sin haber subido el objeto falla con 422
    sol_huerfano = c.post(
        f"/api/v1/proyectos/{proy['id']}/activos/subidas",
        headers=headers,
        json={
            "tipo": "ORIGINAL_AUDIO",
            "nombre_archivo": "fantasma.wav",
            "tipo_mime": "audio/wav",
        },
    ).json()
    fallo_conf = c.post(f"/api/v1/activos/{sol_huerfano['activo_id']}/confirmar", headers=headers)
    assert fallo_conf.status_code == 422

    # RF-23: Crear otro huérfano, avanzar reloj y limpiarlo
    sol_exp = c.post(
        f"/api/v1/proyectos/{proy['id']}/activos/subidas",
        headers=headers,
        json={
            "tipo": "ORIGINAL_AUDIO",
            "nombre_archivo": "olvidado.wav",
            "tipo_mime": "audio/wav",
        },
    ).json()
    assert sol_exp["activo_id"]
    entorno.reloj.avanzar(minutes=90)
    limp = c.post(
        "/api/v1/activos/limpiar-huerfanos",
        headers=headers,
        json={"antiguedad_minutos": 60},
    )
    assert limp.status_code == 200
    assert limp.json()["eliminados"] == 1

    # RF-16, RF-17, RF-18, RF-21: Subir WAV válido, listar, descarga y vista inline
    wav = construir_wav_prueba(4.0)
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="tema.wav",
        tipo_mime="audio/wav",
        contenido=wav,
        duracion_segundos=4.0,
    )
    vista = c.get(f"/api/v1/activos/{audio['id']}/vista", headers=headers)
    assert vista.status_code == 200
    assert vista.json()["disposicion"] == "inline"

    ruta_desc = vista.json()["url"].replace("http://testserver", "")
    descarga = c.get(ruta_desc)
    assert descarga.status_code == 200
    assert descarga.content == wav

    # RF-22: Recortar audio WAV entre 1.0 y 3.0 segundos
    recorte = c.post(
        f"/api/v1/activos/{audio['id']}/recortar",
        headers=headers,
        json={"inicio_segundos": 1.0, "fin_segundos": 3.0},
    )
    assert recorte.status_code == 201
    assert abs(recorte.json()["duracion_segundos"] - 2.0) < 0.2


def test_procesos_bloqueo_borrado_en_uso_cancelacion_reintento_y_sse(
    entorno: EntornoPrueba,
) -> None:
    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="ops@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Orquestación"}).json()
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="cancion.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(3.0),
        duracion_segundos=3.0,
    )

    # Crear proceso de separación
    creado = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke/separar",
        headers=headers,
        json={"audio_activo_id": audio["id"], "calidad_separacion": "alta"},
    )
    assert creado.status_code == 201
    proc_id = creado.json()["proceso_id"]

    # RF-19: No se puede eliminar el audio mientras el proceso está activo
    intento_borrar = c.delete(f"/api/v1/activos/{audio['id']}", headers=headers)
    assert intento_borrar.status_code == 409
    assert intento_borrar.json()["codigo"] == "ASSET_IN_USE"

    # RF-63: Estado de cola
    cola = c.get("/api/v1/cola/estado", headers=headers)
    assert cola.status_code == 200
    assert cola.json()["pendientes"] == 1

    # RF-62: Cancelar proceso
    canc = c.post(f"/api/v1/procesos/{proc_id}/cancelar", headers=headers)
    assert canc.status_code == 200
    assert canc.json()["estado"] == "CANCELLED"

    # RF-59: Reintentar proceso cancelado y ejecutar en worker
    reint = c.post(f"/api/v1/procesos/{proc_id}/reintentar", headers=headers)
    assert reint.status_code == 200
    assert reint.json()["estado"] == "PENDING"

    assert ejecutar_ciclo_unico() is True

    det = c.get(f"/api/v1/procesos/{proc_id}", headers=headers)
    assert det.status_code == 200
    assert det.json()["estado"] == "COMPLETED"
    assert det.json()["progreso"] == 100
    assert det.json()["etapas"][0]["estado"] == "COMPLETED"

    # RF-61: SSE devuelve evento de progreso y cierre al estar COMPLETED
    sse = c.get(f"/api/v1/procesos/{proc_id}/eventos", headers=headers)
    assert sse.status_code == 200
    assert "event: progreso" in sse.text
    assert "event: fin" in sse.text


def test_subida_streaming_rechaza_exceso_sin_dejar_temporales(tmp_path) -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from tiluchi.shared.infrastructure.almacenamiento.local import AlmacenamientoLocal
    from tiluchi.shared.presentation.almacenamiento_local_router import (
        crear_router_almacenamiento_local,
    )
    from tiluchi.shared.presentation.errores_http import registrar_manejadores_error

    alm = AlmacenamientoLocal(str(tmp_path), "http://testserver/api/v1", "secreto-streaming-test-32c")
    app = FastAPI()
    registrar_manejadores_error(app)
    app.include_router(crear_router_almacenamiento_local(alm), prefix="/api/v1")
    cliente = TestClient(app)

    url_ok = alm.url_subida_firmada("p/ok.bin", "application/octet-stream", tamano_max_bytes=16)
    r_ok = cliente.put(url_ok.replace("http://testserver", ""), content=b"12345678")
    assert r_ok.status_code == 200
    assert alm.leer_bytes("p/ok.bin") == b"12345678"

    url_exceso = alm.url_subida_firmada("p/grande.bin", "application/octet-stream", tamano_max_bytes=8)
    r_err = cliente.put(url_exceso.replace("http://testserver", ""), content=b"0123456789ABCDEF")
    assert r_err.status_code == 422
    assert not list(tmp_path.rglob("*.part"))
    assert not alm.inspeccionar_objeto("p/grande.bin").existe

