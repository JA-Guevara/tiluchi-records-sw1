"""Fixtures globales de pruebas de integración con FastAPI TestClient y falsos LSP."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.falsos.adaptadores import (
    AnalizadorAudioFalso,
    AnimadorSvdFalso,
    CanalPushFalso,
    CompositorVideoclipFalso,
    DetectorRostrosFalso,
    DisponibilidadIAFalsa,
    EnviadorCorreoFalso,
    GeneradorImagenFalso,
    GuionistaFalso,
    MedidorDuracionFalso,
    MonitorIALocalFalso,
    ProcesadorVideoFacialFalso,
    ProveedorLLMFalso,
    ReemplazadorRostrosFalso,
    RelojFalso,
    RenderizadorKaraokeFalso,
    SeparadorVozFalso,
    TranscriptorFalso,
)
from tiluchi.config.settings import Settings
from tiluchi.cuentas_acceso import api as cuentas_api
from tiluchi.main import create_app
from tiluchi.notificaciones.domain.entidades import CanalPush
from tiluchi.shared.domain.enums import UserRole


@dataclass
class EntornoPrueba:
    app: FastAPI
    client: TestClient
    reloj: RelojFalso
    correo: EnviadorCorreoFalso
    separador: SeparadorVozFalso
    renderizador_karaoke: RenderizadorKaraokeFalso
    reemplazador_rostros: ReemplazadorRostrosFalso
    procesador_facial: ProcesadorVideoFacialFalso
    generador_imagen: GeneradorImagenFalso
    compositor_videoclip: CompositorVideoclipFalso
    llm: ProveedorLLMFalso
    disponibilidad_ia: DisponibilidadIAFalsa
    push_web: CanalPushFalso
    push_fcm: CanalPushFalso


def _armar_entorno(
    tmp_path: Path,
    *,
    fallar_roformer: bool = False,
    rechazar_nsfw: bool = False,
) -> EntornoPrueba:
    reloj = RelojFalso()
    correo = EnviadorCorreoFalso()
    separador = SeparadorVozFalso(fallar_roformer=fallar_roformer)
    renderizador = RenderizadorKaraokeFalso()
    reemplazador = ReemplazadorRostrosFalso(rechazar_nsfw=rechazar_nsfw)
    proc_facial = ProcesadorVideoFacialFalso()
    gen_img = GeneradorImagenFalso()
    comp_vid = CompositorVideoclipFalso()
    llm = ProveedorLLMFalso()
    disponibilidad = DisponibilidadIAFalsa(encendida=True)
    push_web = CanalPushFalso(CanalPush.WEB_PUSH)
    push_fcm = CanalPushFalso(CanalPush.FCM)

    cfg = Settings(
        _env_file=None,  # type: ignore[call-arg]
        APP_ENV="test",
        JWT_SECRET="clave-secreta-de-pruebas-tiluchirecords-2026-muy-segura",
        DATABASE_URL="sqlite:///:memory:",
        STORAGE_BACKEND="local",
        STORAGE_LOCAL_DIR=str(tmp_path / "storage"),
        STORAGE_PUBLIC_BASE_URL="http://testserver/api/v1",
        MAX_INTENTOS_LOGIN=3,
        MINUTOS_BLOQUEO_LOGIN=10,
    )
    app = create_app(
        cfg,
        crear_tablas=True,
        reloj=reloj,
        adaptadores_extra={
            "correo": correo,
            "medidor_duracion": MedidorDuracionFalso(),
            "separador": separador,
            "transcriptor": TranscriptorFalso(),
            "renderizador_karaoke": renderizador,
            "detector_rostros": DetectorRostrosFalso(),
            "reemplazador_rostros": reemplazador,
            "procesador_video_facial": proc_facial,
            "analizador_audio": AnalizadorAudioFalso(),
            "guionista": GuionistaFalso(),
            "generador_imagen": gen_img,
            "animador_svd": AnimadorSvdFalso(),
            "compositor_videoclip": comp_vid,
            "llm_asistente": llm,
            "monitor_ia": MonitorIALocalFalso(),
            "disponibilidad_ia": disponibilidad,
            "canales_push": {CanalPush.WEB_PUSH: push_web, CanalPush.FCM: push_fcm},
        },
    )
    client = TestClient(app)
    return EntornoPrueba(
        app=app,
        client=client,
        reloj=reloj,
        correo=correo,
        separador=separador,
        renderizador_karaoke=renderizador,
        reemplazador_rostros=reemplazador,
        procesador_facial=proc_facial,
        generador_imagen=gen_img,
        compositor_videoclip=comp_vid,
        llm=llm,
        disponibilidad_ia=disponibilidad,
        push_web=push_web,
        push_fcm=push_fcm,
    )


@pytest.fixture
def entorno(tmp_path: Path) -> EntornoPrueba:
    return _armar_entorno(tmp_path)


@pytest.fixture
def fabrica_entorno(tmp_path: Path):
    def _crear(**kwargs: Any) -> EntornoPrueba:
        return _armar_entorno(tmp_path, **kwargs)

    return _crear


def registrar_y_autenticar(
    client: TestClient,
    *,
    correo: str = "artista@tiluchi.com",
    contrasena: str = "Tiluchi2026",
    nombre: str = "Artista Prueba",
    es_admin: bool = False,
) -> tuple[dict[str, str], dict[str, Any]]:
    resp = client.post(
        "/api/v1/auth/registro",
        json={"correo": correo, "contrasena": contrasena, "nombre": nombre},
    )
    assert resp.status_code == 201, resp.text
    datos = resp.json()
    if es_admin:
        cuentas_api.cambiar_rol_usuario(datos["usuario"]["id"], UserRole.ADMIN)
    headers = {"Authorization": f"Bearer {datos['access_token']}"}
    return headers, datos["usuario"]


def subir_activo_completo(
    client: TestClient,
    headers: dict[str, str],
    proyecto_id: str,
    *,
    tipo: str,
    nombre_archivo: str,
    tipo_mime: str,
    contenido: bytes,
    duracion_segundos: float | None = None,
) -> dict[str, Any]:
    sol = client.post(
        f"/api/v1/proyectos/{proyecto_id}/activos/subidas",
        headers=headers,
        json={
            "tipo": tipo,
            "nombre_archivo": nombre_archivo,
            "tipo_mime": tipo_mime,
            "tamano_estimado_bytes": len(contenido),
            "duracion_segundos": duracion_segundos,
        },
    )
    assert sol.status_code == 201, sol.text
    info = sol.json()
    ruta_put = info["url_subida"].replace("http://testserver", "")
    put = client.put(ruta_put, content=contenido)
    assert put.status_code == 200, put.text
    conf = client.post(
        f"/api/v1/activos/{info['activo_id']}/confirmar",
        headers=headers,
        json={"duracion_segundos": duracion_segundos},
    )
    assert conf.status_code == 200, conf.text
    return conf.json()
