from tiluchi.asistente_creativo.infrastructure.proveedor_respaldo import ProveedorLLMConRespaldo
from tiluchi.shared.infrastructure.ia_local.cliente_ollama import ClienteOllama
from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM
from tiluchi.shared.infrastructure.llm.cliente_gemini import ClienteGemini


def test_rf65_respaldo_identificado():
    cadena = CadenaLLM(
        modo="auto",
        ollama=ClienteOllama("http://localhost:11434"),
        gemini=ClienteGemini("", "gemini-3.5-flash-lite"),
    )
    llm = ProveedorLLMConRespaldo(cadena=cadena)
    respuesta, proveedor = llm.responder(
        [{"role": "user", "content": "ayuda"}], permitir_ollama=False
    )
    assert proveedor == "respaldo_local"
    assert "sin IA generativa" in respuesta
