"""Control de la IA por .env (IA_PROVEEDOR), con el mismo criterio que el diagramador."""

from __future__ import annotations

import pytest
from pydantic import ValidationError as ErrorPydantic

from tiluchi.config.settings import Settings
from tiluchi.shared.domain.errores import ServiceUnavailableError
from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM

_SECRETO = "clave-secreta-de-pruebas-tiluchirecords-2026-muy-segura"


class OllamaFalso:
    modelo = "qwen3:4b"

    def __init__(self, encendido: bool = True) -> None:
        self.encendido = encendido
        self.llamadas = 0

    def salud(self) -> dict:
        return {"disponible": self.encendido}

    def chat(self, mensajes, *, formato_json=False) -> str:
        self.llamadas += 1
        if not self.encendido:
            raise ServiceUnavailableError("apagado", code="LLM_UNAVAILABLE")
        return "respuesta-ollama"


class GeminiFalso:
    nombre = "gemini"
    modelo = "gemini-3.5-flash-lite"

    def __init__(self, con_clave: bool = True) -> None:
        self.con_clave = con_clave
        self.llamadas = 0

    def configurado(self) -> bool:
        return self.con_clave

    def chat(self, mensajes, *, formato_json=False) -> str:
        self.llamadas += 1
        return "respuesta-gemini"


MENSAJES = [{"role": "user", "content": "hola"}]


def test_auto_usa_ollama_primero():
    cadena = CadenaLLM(modo="auto", ollama=OllamaFalso(), gemini=GeminiFalso())
    assert cadena.responder(MENSAJES) == ("respuesta-ollama", "ollama")


def test_auto_cae_a_gemini_si_ollama_esta_apagado():
    gemini = GeminiFalso()
    cadena = CadenaLLM(modo="auto", ollama=OllamaFalso(encendido=False), gemini=gemini)
    assert cadena.responder(MENSAJES) == ("respuesta-gemini", "gemini")
    assert cadena.estado()["proveedor_activo"].startswith("gemini")


def test_gemini_primero_y_ollama_de_respaldo_sin_clave():
    ollama = OllamaFalso()
    assert CadenaLLM(modo="gemini", ollama=ollama, gemini=GeminiFalso()).responder(MENSAJES)[1] == "gemini"
    sin_clave = CadenaLLM(modo="gemini", ollama=ollama, gemini=GeminiFalso(con_clave=False))
    assert sin_clave.responder(MENSAJES) == ("respuesta-ollama", "ollama")


def test_reglas_no_llama_a_ninguna_ia():
    ollama, gemini = OllamaFalso(), GeminiFalso()
    cadena = CadenaLLM(modo="reglas", ollama=ollama, gemini=gemini)
    assert cadena.responder(MENSAJES) is None
    assert ollama.llamadas == gemini.llamadas == 0
    assert cadena.estado()["proveedor_activo"] == "reglas"


def test_gpu_ocupada_salta_ollama():
    ollama = OllamaFalso()
    cadena = CadenaLLM(modo="auto", ollama=ollama, gemini=GeminiFalso())
    assert cadena.responder(MENSAJES, permitir_local=False)[1] == "gemini"
    assert ollama.llamadas == 0


def test_settings_lee_nombres_del_diagramador_y_los_anteriores(monkeypatch):
    monkeypatch.setenv("OLLAMA_URL", "http://pc-local:11434")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("IA_PROVEEDOR", "gemini")
    cfg = Settings(_env_file=None, JWT_SECRET=_SECRETO)  # type: ignore[call-arg]
    assert cfg.OLLAMA_BASE_URL == "http://pc-local:11434"
    assert cfg.AI_API_KEY == "clave-de-prueba"
    assert cfg.IA_PROVEEDOR == "gemini"
    assert cfg.OLLAMA_THINK is False


def test_settings_rechaza_proveedor_desconocido(monkeypatch):
    monkeypatch.setenv("IA_PROVEEDOR", "chatgpt")
    with pytest.raises(ErrorPydantic):
        Settings(_env_file=None, JWT_SECRET=_SECRETO)  # type: ignore[call-arg]


def test_transporte_no_configurado_no_rompe_salud_ni_respaldo(monkeypatch):
    import httpx

    from tiluchi.shared.infrastructure.ia_local.cliente_ollama import ClienteOllama
    from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
        ClienteServidorModelos,
    )
    from tiluchi.shared.infrastructure.llm.cliente_gemini import ClienteGemini

    def sin_transporte(*args, **kwargs):
        raise ImportError("Dependencia opcional del proxy no disponible")

    monkeypatch.setattr(httpx, "Client", sin_transporte)
    ollama = ClienteOllama("http://localhost:11434")
    gemini = ClienteGemini("clave-de-prueba", "modelo-de-prueba")
    modelos = ClienteServidorModelos("http://localhost:8100")
    assert ollama.salud() == {"disponible": False, "modelos": []}
    assert CadenaLLM(modo="auto", ollama=ollama, gemini=GeminiFalso()).responder(MENSAJES) == (
        "respuesta-gemini",
        "gemini",
    )
    assert CadenaLLM(modo="auto", ollama=ollama, gemini=gemini).responder(MENSAJES) is None
    with pytest.raises(ServiceUnavailableError) as error:
        modelos.salud()
    assert error.value.code == "AI_UNREACHABLE"


def test_limpiar_pensamiento_llm_quita_bloques_think():
    from tiluchi.shared.infrastructure.ia_local.cliente_ollama import limpiar_pensamiento_llm

    assert limpiar_pensamiento_llm("Okay let me think...</think>\n\n¡Hola!") == "¡Hola!"
    assert limpiar_pensamiento_llm("<think>razonamiento</think>Respuesta limpia") == "Respuesta limpia"
    assert limpiar_pensamiento_llm("Texto normal") == "Texto normal"
