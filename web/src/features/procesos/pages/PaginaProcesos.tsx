import { useState } from "react";
import { useParams, useSearchParams } from "react-router";
import { Cpu, Film, Layers, Mic, ScanFace } from "lucide-react";
import { Encabezado, Insignia, Panel, ResultadoConsulta } from "@/shared/ui";
import { ProcesoPanel } from "../components/ProcesoPanel";
import { useCola, useProcesos } from "../api/procesos";

type FiltroModulo = "todos" | "videoclip" | "karaoke" | "rostros";

const MODULOS: {
  id: FiltroModulo;
  etiqueta: string;
  icono: typeof Layers;
  tipos?: string[];
  titulo: string;
  subtitulo: string;
}[] = [
  {
    id: "todos",
    etiqueta: "Todos",
    icono: Layers,
    titulo: "Seguimiento y resultados",
    subtitulo: "Revisa el avance en vivo y reproduce o descarga tus producciones terminadas.",
  },
  {
    id: "videoclip",
    etiqueta: "Videoclip",
    icono: Film,
    tipos: [
      "PRODUCE_VIDEOCLIP",
      "ANALYZE_AUDIO",
      "GENERATE_STORYBOARD",
      "GENERATE_VIDEO_CLIPS",
      "COMPOSE_VIDEOCLIP",
    ],
    titulo: "Producciones de videoclip",
    subtitulo:
      "Reproduce el vídeo final, abre las escenas generadas o consulta análisis musicales.",
  },
  {
    id: "karaoke",
    etiqueta: "Karaoke",
    icono: Mic,
    tipos: ["GENERATE_KARAOKE", "AUDIO_SEPARATION", "GENERATE_FINAL_MIX"],
    titulo: "Producciones de karaoke y pistas",
    subtitulo: "Escucha pistas instrumentales, voces separadas y reproduce tus vídeos karaoke.",
  },
  {
    id: "rostros",
    etiqueta: "Reemplazo facial",
    icono: ScanFace,
    tipos: ["FACE_SWAP", "FACE_SWAP_PREVIEW", "ANALYZE_VIDEO_FACES"],
    titulo: "Producciones de reemplazo facial",
    subtitulo: "Consulta vistas previas, rostros detectados y vídeos finales generados con IA.",
  },
];

export function PaginaProcesos() {
  const id = useParams().proyectoId ?? "";
  const [params] = useSearchParams();
  const seleccionado = params.get("proceso") ?? undefined;
  const [modulo, setModulo] = useState<FiltroModulo>("todos");
  const cola = useCola();
  const procesos = useProcesos(id);
  const activo = MODULOS.find((m) => m.id === modulo) ?? MODULOS[0];
  const todos = procesos.data ?? [];

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Procesos"
        descripcion="Monitorea la cola en tiempo real, el estado de la GPU y tus resultados organizados por módulo."
      />
      <Panel className="space-y-2">
        <ResultadoConsulta pendiente={cola.isPending} error={cola.error}>
          {cola.data && (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <span
                  className={
                    "flex h-9 w-9 items-center justify-center rounded-xl " +
                    (cola.data.ia_disponible
                      ? "bg-emerald-500/15 text-emerald-500"
                      : "bg-amber-500/15 text-amber-500")
                  }
                >
                  <Cpu size={18} aria-hidden="true" />
                </span>
                <div>
                  <p className="font-semibold text-sm">
                    IA {cola.data.ia_disponible ? "conectada" : "sin conexión"} · GPU{" "}
                    {cola.data.gpu_ocupada ? "ocupada" : "disponible"}
                  </p>
                  <p className="text-xs text-zinc-500">{cola.data.detalle}</p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <Insignia tono={cola.data.ia_disponible ? "exito" : "aviso"}>
                  {cola.data.ia_disponible ? "Lista para producir" : "Esperando IA local"}
                </Insignia>
                <Insignia tono="neutro">{cola.data.pendientes} en cola</Insignia>
              </div>
            </div>
          )}
        </ResultadoConsulta>
      </Panel>

      <div
        role="tablist"
        aria-label="Filtrar procesos por módulo"
        className="flex flex-wrap gap-2 border-b border-zinc-200 dark:border-zinc-800 pb-3"
      >
        {MODULOS.map((m) => {
          const Icono = m.icono;
          const esActivo = m.id === modulo;
          const cantidad = m.tipos
            ? todos.filter((x) => m.tipos!.includes(x.tipo)).length
            : todos.length;
          return (
            <button
              key={m.id}
              type="button"
              role="tab"
              aria-selected={esActivo}
              onClick={() => setModulo(m.id)}
              className={
                "inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition " +
                (esActivo
                  ? "bg-brand-500 text-zinc-950 shadow-sm"
                  : "bg-zinc-100 dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-200 dark:hover:bg-zinc-800")
              }
            >
              <Icono size={15} aria-hidden="true" />
              <span>{m.etiqueta}</span>
              <span
                className={
                  "rounded-full px-1.5 py-0.5 text-[11px] tabular-nums " +
                  (esActivo
                    ? "bg-zinc-950/15 text-zinc-950"
                    : "bg-zinc-200 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400")
                }
              >
                {cantidad}
              </span>
            </button>
          );
        })}
      </div>

      <ProcesoPanel
        key={`${seleccionado ?? ""}-${modulo}`}
        proyectoId={id}
        seleccion={seleccionado}
        tipos={activo.tipos}
        titulo={activo.titulo}
        subtitulo={activo.subtitulo}
      />
    </section>
  );
}
