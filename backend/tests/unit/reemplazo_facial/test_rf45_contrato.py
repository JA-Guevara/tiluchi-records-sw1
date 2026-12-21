import httpx
import pytest

from tiluchi.reemplazo_facial.infrastructure.adaptador_ia import ReemplazadorRostrosServidorModelos
from tiluchi.shared.domain.errores import ExternalGatewayError, ValidationError
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import ClienteServidorModelos


@pytest.mark.parametrize(
    "status,detail,code",
    [
        (422, {"codigo": "contenido_rechazado"}, "AI_CONTENT_REJECTED"),
        (422, "nsfw texto incidental", "AI_INVALID_INPUT"),
        (500, "safety runtime error", "AI_MODEL_ERROR"),
    ],
)
def test_rf45_contrato_tipado(status, detail, code):
    cliente = ClienteServidorModelos("http://localhost:8100")
    with pytest.raises((ValidationError, ExternalGatewayError)) as exc:
        cliente._manejar_respuesta(httpx.Response(status, json={"detail": detail}))
    assert exc.value.code == code


def test_rf45_adaptador_traduce_codigo(monkeypatch):
    cliente = ClienteServidorModelos("http://localhost:8100")

    def rechazo(*args, **kwargs):
        raise ValidationError("rechazado", code="AI_CONTENT_REJECTED")

    monkeypatch.setattr(cliente, "reemplazar_rostro", rechazo)
    with pytest.raises(ValidationError) as exc:
        ReemplazadorRostrosServidorModelos(cliente).reemplazar_en_video(
            nombre_video="v.mp4", video_bytes=b"v", nombre_foto="f.jpg", foto_bytes=b"f"
        )
    assert exc.value.code == "CONTENT_POLICY_VIOLATION"


def test_rf39_identificadores_reales_del_detector(monkeypatch):
    from tiluchi.reemplazo_facial.infrastructure.adaptador_ia import DetectorRostrosServidorModelos

    cliente = ClienteServidorModelos("http://localhost:8100")
    monkeypatch.setattr(
        cliente,
        "detectar_rostros",
        lambda *a, **kw: {
            "rostros": [
                {
                    "id": "rostro-1",
                    "frame_referencia": 12,
                    "posicion_rostro": 2,
                    "miniatura_url": "/resultados/id/rostro.jpg",
                }
            ]
        },
    )
    monkeypatch.setattr(cliente, "descargar_resultado", lambda ruta: b"miniatura")
    borrados = []
    monkeypatch.setattr(cliente, "borrar_resultado", borrados.append)
    rostros = DetectorRostrosServidorModelos(cliente).detectar("v.mp4", b"video")
    assert rostros[0].indice == 0
    assert rostros[0].frame_referencia == 12
    assert rostros[0].posicion_rostro == 2
    assert len(borrados) == 1
