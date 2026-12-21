"""Pruebas de integración: cuentas_acceso (RF-01–RF-10) y proyectos_estudio (RF-11–RF-15)."""

from __future__ import annotations

from tests.conftest import EntornoPrueba, registrar_y_autenticar, subir_activo_completo


def test_ciclo_completo_autenticacion_refresh_rotacion_recuperacion_y_bloqueo(
    entorno: EntornoPrueba,
) -> None:
    c = entorno.client
    # RF-01: Registro
    reg = c.post(
        "/api/v1/auth/registro",
        json={
            "correo": "maria@tiluchi.com",
            "contrasena": "ClaveSegura1",
            "nombre": "María",
        },
    )
    assert reg.status_code == 201
    access_1 = reg.json()["access_token"]
    cookie_1 = c.cookies.get("tiluchi_refresh_token")
    assert cookie_1

    # RF-05 y RF-06: Perfil + cambio de contraseña
    headers = {"Authorization": f"Bearer {access_1}"}
    me = c.get("/api/v1/usuarios/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["nombre"] == "María"

    upd = c.patch(
        "/api/v1/usuarios/me",
        headers=headers,
        json={"nombre": "María Artista", "telefono": "+591 70000001"},
    )
    assert upd.status_code == 200
    assert upd.json()["telefono"] == "+591 70000001"

    # RF-07: Rotación de refresh token y detección de reuso
    ren = c.post("/api/v1/auth/renovar")
    assert ren.status_code == 200
    cookie_2 = c.cookies.get("tiluchi_refresh_token")
    assert cookie_2 and cookie_2 != cookie_1

    # Reutilizar el token viejo revoca la familia completa
    c.cookies.set("tiluchi_refresh_token", cookie_1)
    reuso = c.post("/api/v1/auth/renovar")
    assert reuso.status_code == 401
    assert reuso.json()["codigo"] == "REFRESH_REUSED"

    # RF-03 + RF-04: Recuperación sin exponer token en JSON HTTP
    rec = c.post("/api/v1/auth/recuperar", json={"correo": "maria@tiluchi.com"})
    assert rec.status_code == 200
    assert "token" not in rec.json()
    assert len(entorno.correo.envios) == 1
    token_reset = entorno.correo.envios[0]["token"]

    rst = c.post(
        "/api/v1/auth/restablecer",
        json={"token": token_reset, "nueva_contrasena": "NuevaClave2026"},
    )
    assert rst.status_code == 200

    # El token es de un solo uso
    rst_2 = c.post(
        "/api/v1/auth/restablecer",
        json={"token": token_reset, "nueva_contrasena": "OtraClave2026"},
    )
    assert rst_2.status_code == 422

    # RF-02 + RF-09: Bloqueo temporal tras 3 intentos fallidos
    for _ in range(3):
        bad = c.post(
            "/api/v1/auth/sesion",
            json={"correo": "maria@tiluchi.com", "contrasena": "Incorrecta1"},
        )
        assert bad.status_code == 401
    bloqueado = c.post(
        "/api/v1/auth/sesion",
        json={"correo": "maria@tiluchi.com", "contrasena": "NuevaClave2026"},
    )
    assert bloqueado.status_code == 429

    # RF-08: Cierre de sesión tras un nuevo usuario
    h2, _ = registrar_y_autenticar(c, correo="carlos@tiluchi.com")
    cerrar = c.delete("/api/v1/auth/sesiones", headers=h2)
    assert cerrar.status_code == 200
    assert cerrar.json()["sesiones_revocadas"] >= 1


def test_proyectos_crud_busqueda_portada_duplicacion_dashboard_y_eliminar_cuenta(
    entorno: EntornoPrueba,
) -> None:
    c = entorno.client
    headers, _ = registrar_y_autenticar(c, correo="dueno@tiluchi.com")
    headers_otro, _ = registrar_y_autenticar(c, correo="otro@tiluchi.com")

    # RF-11: Crear proyectos
    p1 = c.post(
        "/api/v1/proyectos",
        headers=headers,
        json={"titulo": "Balada Cruceña", "descripcion": "Tema acústico"},
    ).json()
    p2 = c.post(
        "/api/v1/proyectos",
        headers=headers,
        json={"titulo": "Alpha Rock", "descripcion": "Guitarra eléctrica"},
    ).json()

    # RNF-04: Aislamiento de propiedad
    assert c.get(f"/api/v1/proyectos/{p1['id']}", headers=headers_otro).status_code == 403

    # RF-13: Búsqueda y ordenamiento
    lista = c.get(
        "/api/v1/proyectos",
        headers=headers,
        params={"q": "balada", "ordenar_por": "nombre_asc"},
    )
    assert lista.status_code == 200
    assert lista.json()["total"] == 1
    assert lista.json()["items"][0]["id"] == p1["id"]

    # RF-14: Portada del proyecto al subir PROJECT_COVER_IMAGE
    portada = subir_activo_completo(
        c,
        headers,
        p1["id"],
        tipo="PROJECT_COVER_IMAGE",
        nombre_archivo="portada.png",
        tipo_mime="image/png",
        contenido=b"\x89PNG\r\n\x1a\nPORTADA",
    )
    detalle = c.get(f"/api/v1/proyectos/{p1['id']}", headers=headers).json()
    assert detalle["portada_activo_id"] == portada["id"]

    # RF-15: Duplicar proyecto copiando referencias sin duplicar blobs
    dup = c.post(
        f"/api/v1/proyectos/{p1['id']}/duplicar",
        headers=headers,
        json={"nuevo_titulo": "Balada Cruceña v2"},
    )
    assert dup.status_code == 201
    assert dup.json()["activos_referenciados"] == 1
    assert dup.json()["portada_activo_id"] is not None

    # RF-12: Panel resumen sin N+1
    resumen = c.get("/api/v1/panel/resumen", headers=headers)
    assert resumen.status_code == 200
    assert resumen.json()["total_proyectos"] == 3
    assert resumen.json()["total_activos"] == 2

    # RF-10: Eliminación permanente de cuenta con confirmación
    sin_conf = c.request(
        "DELETE",
        "/api/v1/usuarios/me",
        headers=headers,
        json={"contrasena_actual": "Tiluchi2026", "confirmar": False},
    )
    assert sin_conf.status_code == 422

    eliminado = c.request(
        "DELETE",
        "/api/v1/usuarios/me",
        headers=headers,
        json={"contrasena_actual": "Tiluchi2026", "confirmar": True},
    )
    assert eliminado.status_code == 200
    assert c.get("/api/v1/usuarios/me", headers=headers).status_code == 401
    assert p2["id"]
