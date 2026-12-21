from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from tiluchi.asistente_creativo.contenedor import servicio_conversar_asistente
from tiluchi.asistente_creativo.features.conversar_asistente.schemas import (
    AccionSugeridaSalida,
    EnviarMensajeEntrada,
    MensajeAsistenteSalida,
)
from tiluchi.asistente_creativo.features.conversar_asistente.service import (
    ContextoPantalla,
    ServicioConversarAsistente,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)
from tiluchi.shared.presentation.sse import formatear_evento_sse

router = APIRouter(prefix="/asistente", tags=["Asistente Creativo"])


def _a_contexto(datos: EnviarMensajeEntrada) -> ContextoPantalla | None:
    if datos.contexto is None:
        return None
    return ContextoPantalla(
        pantalla=datos.contexto.pantalla,
        proyecto_id=datos.contexto.proyecto_id,
        proceso_id=datos.contexto.proceso_id,
    )


@router.post("/mensajes", response_model=None)
async def enviar_mensaje_asistente(
    datos: EnviarMensajeEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioConversarAsistente = Depends(servicio_conversar_asistente),
) -> MensajeAsistenteSalida | StreamingResponse:
    contexto = _a_contexto(datos)
    if not datos.stream:
        res = servicio.conversar(
            usuario_id=usuario.id,
            mensaje=datos.mensaje,
            proyecto_id=datos.proyecto_id,
            conversacion_id=datos.conversacion_id,
            contexto=contexto,
        )
        return MensajeAsistenteSalida(
            conversacion_id=res.conversacion_id,
            mensaje_id=res.mensaje_respuesta.id,
            respuesta=res.mensaje_respuesta.contenido,
            proveedor=res.proveedor,
            gpu_ocupada=res.gpu_ocupada,
            creado_en=res.mensaje_respuesta.creado_en,
            acciones=[
                AccionSugeridaSalida(
                    tipo=a.tipo,
                    titulo=a.titulo,
                    descripcion=a.descripcion,
                    parametros=a.parametros,
                )
                for a in res.acciones
            ],
        )

    conv, iterador, proveedor, gpu_ocupada, validado, estado_stream = servicio.preparar_stream(  # type: ignore[misc]
        usuario_id=usuario.id,
        mensaje=datos.mensaje,
        proyecto_id=datos.proyecto_id,
        conversacion_id=datos.conversacion_id,
        contexto=contexto,
    )

    async def generador() -> AsyncIterator[str]:
        acumulado: list[str] = []
        filtro = servicio.crear_filtro_stream()
        yield formatear_evento_sse(
            "inicio",
            {
                "conversacion_id": conv.id,
                "proveedor": proveedor,
                "gpu_ocupada": gpu_ocupada,
            },
        )
        async for fragmento in iterador:
            acumulado.append(fragmento)
            visible = filtro.procesar(fragmento)
            if visible:
                yield formatear_evento_sse("token", {"texto": visible})
        cola_visible = filtro.finalizar()
        if cola_visible:
            yield formatear_evento_sse("token", {"texto": cola_visible})
        proveedor_final = str(estado_stream.get("proveedor") or proveedor)
        msg, acciones = servicio.registrar_respuesta_stream(
            conv, "".join(acumulado), proveedor_final, validado=validado
        )
        acciones_json = [
            {
                "tipo": a.tipo,
                "titulo": a.titulo,
                "descripcion": a.descripcion,
                "parametros": a.parametros,
            }
            for a in acciones
        ]
        if acciones_json:
            yield formatear_evento_sse("acciones", {"acciones": acciones_json})
        yield formatear_evento_sse(
            "fin",
            {
                "conversacion_id": conv.id,
                "mensaje_id": msg.id,
                "proveedor": proveedor_final,
                "acciones": acciones_json,
            },
        )

    return StreamingResponse(
        generador(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
