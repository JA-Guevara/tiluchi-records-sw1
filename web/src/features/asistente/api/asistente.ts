import { useQuery } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { abrirEventos } from "@/shared/api/sse";
import { useMutacion } from "@/shared/api/mutacion";
import type { Dto } from "@/shared/api/tipos";
import type { AccionAsistente } from "../model/contexto";

export const useConversaciones = (proyecto_id: string) =>
  useQuery({
    queryKey: ["conversaciones", proyecto_id],
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/proyectos/{proyecto_id}/asistente/conversaciones", {
          params: { path: { proyecto_id } },
        }),
      ),
    enabled: !!proyecto_id,
  });

export const useConversacion = (conversacion_id: string) =>
  useQuery({
    queryKey: ["conversacion", conversacion_id],
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/asistente/conversaciones/{conversacion_id}", {
          params: { path: { conversacion_id } },
        }),
      ),
    enabled: !!conversacion_id,
  });

export const useBorrarConversacion = () =>
  useMutacion(
    (conversacion_id: string) =>
      exigir(
        cliente.DELETE("/api/v1/asistente/conversaciones/{conversacion_id}", {
          params: { path: { conversacion_id } },
        }),
      ),
    [["conversaciones"], ["conversacion"]],
  );

export const useIdeas = (proyecto_id: string) =>
  useMutacion((body: Dto<"PedirIdeasGuionEntrada">) =>
    exigir(
      cliente.POST("/api/v1/proyectos/{proyecto_id}/asistente/ideas-guion", {
        params: { path: { proyecto_id } },
        body,
      }),
    ),
  );

export const usePublicacion = (proyecto_id: string) =>
  useMutacion((body: Dto<"PedirPublicacionEntrada">) =>
    exigir(
      cliente.POST("/api/v1/proyectos/{proyecto_id}/asistente/publicacion", {
        params: { path: { proyecto_id } },
        body,
      }),
    ),
  );

function leerAcciones(valor: unknown): AccionAsistente[] {
  if (!Array.isArray(valor)) return [];
  return valor
    .filter((x): x is Record<string, unknown> => Boolean(x && typeof x === "object"))
    .map((x) => ({
      tipo: String(x.tipo ?? ""),
      titulo: String(x.titulo ?? ""),
      descripcion: String(x.descripcion ?? ""),
      parametros:
        x.parametros && typeof x.parametros === "object"
          ? (x.parametros as Record<string, unknown>)
          : {},
    }))
    .filter((a) => Boolean(a.tipo && a.titulo));
}

export async function conversar(
  body: Dto<"EnviarMensajeEntrada">,
  senal: AbortSignal,
  onToken: (texto: string) => void,
  onInicio: (id: string, proveedor: string) => void,
  onAcciones?: (acciones: AccionAsistente[]) => void,
  onFin?: (id: string, proveedor: string) => void,
) {
  const eventos = await abrirEventos("/api/v1/asistente/mensajes", {
    metodo: "POST",
    cuerpo: { ...body, stream: true },
    senal,
  });
  let fin = false;
  let accionesEmitidas = false;
  for await (const e of eventos) {
    if (!e.datos || typeof e.datos !== "object") continue;
    const d = e.datos as Record<string, unknown>;
    if (e.evento === "inicio") onInicio(String(d.conversacion_id), String(d.proveedor));
    if (e.evento === "token") onToken(String(d.texto ?? ""));
    if (e.evento === "acciones") {
      const lista = leerAcciones(d.acciones);
      if (lista.length > 0) {
        accionesEmitidas = true;
        onAcciones?.(lista);
      }
    }
    if (e.evento === "fin") {
      fin = true;
      if (d.conversacion_id && d.proveedor) {
        onFin?.(String(d.conversacion_id), String(d.proveedor));
      }
      if (!accionesEmitidas && d.acciones) {
        const lista = leerAcciones(d.acciones);
        if (lista.length > 0) onAcciones?.(lista);
      }
    }
  }
  if (!fin && !senal.aborted) throw new Error("La respuesta se interrumpió antes de finalizar.");
}

/** IA-06 / RNF-SEG-02: ejecuta una acción sugerida solo tras confirmación explícita del usuario. */
export async function ejecutarAccionConfirmada(
  accion: AccionAsistente,
): Promise<{ mensaje: string; navegarA?: string }> {
  const p = accion.parametros;
  if (accion.tipo === "abrir_pantalla") {
    const ruta = String(p.ruta ?? "");
    if (!ruta.startsWith("/")) throw new Error("Ruta inválida.");
    return { mensaje: "Abriendo pantalla solicitada.", navegarA: ruta };
  }
  if (accion.tipo === "crear_proyecto") {
    const creado = await exigir(
      cliente.POST("/api/v1/proyectos", {
        body: {
          titulo: String(p.titulo ?? "Nueva producción Tiluchi"),
          descripcion: p.descripcion ? String(p.descripcion) : null,
        },
      }),
    );
    return {
      mensaje: `Proyecto "${creado.titulo}" creado.`,
      navegarA: `/proyectos/${creado.id}/archivos`,
    };
  }
  if (accion.tipo === "separar_audio") {
    const proyecto_id = String(p.proyecto_id ?? "");
    const audio_activo_id = String(p.audio_activo_id ?? "");
    const calidad = p.calidad_separacion === "rapida" ? "rapida" : "alta";
    const res = await exigir(
      cliente.POST("/api/v1/proyectos/{proyecto_id}/karaoke/separar", {
        params: { path: { proyecto_id } },
        body: { audio_activo_id, calidad_separacion: calidad },
      }),
    );
    return {
      mensaje: "Separación iniciada en la cola.",
      navegarA: `/proyectos/${proyecto_id}/procesos?proceso=${res.proceso_id}`,
    };
  }
  if (accion.tipo === "reintentar_proceso") {
    const proceso_id = String(p.proceso_id ?? "");
    await exigir(
      cliente.POST("/api/v1/procesos/{proceso_id}/reintentar", {
        params: { path: { proceso_id } },
      }),
    );
    return { mensaje: "Proceso reencolado correctamente." };
  }
  throw new Error("Esta acción requiere editarse directamente en su pantalla.");
}
