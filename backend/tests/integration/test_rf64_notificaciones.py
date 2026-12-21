from tests.conftest import registrar_y_autenticar, subir_activo_completo
from tests.falsos.adaptadores import construir_wav_prueba
from tiluchi.worker import ejecutar_ciclo_unico


def test_rf64_aviso_persistente_aislado_y_leido(entorno):
    c = entorno.client
    h, _ = registrar_y_autenticar(c, correo="aviso@tiluchi.com")
    otro, _ = registrar_y_autenticar(c, correo="otroaviso@tiluchi.com")
    p = c.post("/api/v1/proyectos", headers=h, json={"titulo": "Avisos"}).json()
    a = subir_activo_completo(
        c,
        h,
        p["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="tema.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(2.0),
    )
    job = c.post(
        f"/api/v1/proyectos/{p['id']}/karaoke/separar",
        headers=h,
        json={"audio_activo_id": a["id"], "calidad_separacion": "alta"},
    ).json()["proceso_id"]
    assert c.get("/api/v1/notificaciones", headers=h).json() == []
    assert ejecutar_ciclo_unico()
    notificaciones = c.get("/api/v1/notificaciones", headers=h).json()
    assert len(notificaciones) == 1
    aviso = notificaciones[0]
    assert aviso["proceso_id"] == job and aviso["estado"] == "COMPLETED"
    assert c.get("/api/v1/notificaciones", headers=otro).json() == []
    ruta = f"/api/v1/notificaciones/{aviso['id']}/leer"
    assert c.patch(ruta, headers=otro).status_code == 404
    assert c.patch(ruta, headers=h).status_code == 204
    assert c.get("/api/v1/notificaciones", headers=h).json() == []
    assert c.get("/api/v1/notificaciones?solo_no_leidas=false", headers=h).json()[0]["leida_en"]
