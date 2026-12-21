import { useState, type ReactNode } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  ListChecks,
  Loader2,
  RotateCcw,
  XCircle,
} from "lucide-react";
import { ResultadosProceso } from "./ResultadosProceso";
import {
  useAprobar,
  useCancelar,
  useCola,
  useProceso,
  useProcesos,
  useReintentar,
} from "../api/procesos";
import { activo, estadoTexto, etapaTexto, tipoTexto } from "../model/estado";
import {
  Panel,
  Boton,
  Aviso,
  Selector,
  ResultadoConsulta,
  DialogoConfirmacion,
  Insignia,
  useToast,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import type { Dto } from "@/shared/api/tipos";

function IconoEtapa({ estado }: { estado: string }) {
  if (estado === "COMPLETED") {
    return <CheckCircle2 size={15} className="text-emerald-500 shrink-0" aria-hidden="true" />;
  }
  if (estado === "PROCESSING") {
    return (
      <Loader2 size={15} className="text-brand-500 animate-spin shrink-0" aria-hidden="true" />
    );
  }
  if (estado === "WAITING_USER") {
    return <AlertCircle size={15} className="text-amber-500 shrink-0" aria-hidden="true" />;
  }
  if (estado === "FAILED") {
    return <XCircle size={15} className="text-red-500 shrink-0" aria-hidden="true" />;
  }
  return <Clock size={15} className="text-zinc-400 shrink-0" aria-hidden="true" />;
}

function puntoEstado(estado: string): string {
  if (estado === "COMPLETED") return "bg-emerald-500";
  if (estado === "PROCESSING") return "bg-brand-500 animate-pulse";
  if (estado === "WAITING_USER") return "bg-amber-500";
  if (estado === "FAILED") return "bg-red-500";
  return "bg-zinc-400";
}

export function ProcesoPanel({
  proyectoId,
  tipos,
  seleccion,
  titulo,
  subtitulo,
  ocultarResultadosEnTipos,
  revision,
}: {
  proyectoId: string;
  tipos?: string[];
  seleccion?: string;
  titulo?: string;
  subtitulo?: string;
  ocultarResultadosEnTipos?: string[];
  revision?: (proceso: Dto<"ProcesoDetalleSalida">) => ReactNode;
}) {
  const q = useProcesos(proyectoId);
  const cola = useCola();
  const [elegido, setElegido] = useState("");
  const [cancelarId, setCancelarId] = useState<string | null>(null);
  const toast = useToast();
  const lista = q.data?.filter((p) => !tipos || tipos.includes(p.tipo)) ?? [];
  const elegidoValido = elegido && lista.some((x) => x.id === elegido) ? elegido : "";
  const seleccionValida = seleccion && lista.some((x) => x.id === seleccion) ? seleccion : "";
  const id = elegidoValido || seleccionValida || lista[0]?.id;
  const p = useProceso(id);
  const cancelar = useCancelar();
  const reintentar = useReintentar();
  const aprobar = useAprobar();
  const [error, setError] = useState("");
  const d = p.data;
  const actuar = (accion: () => Promise<unknown>) => {
    setError("");
    void accion().catch((e) => setError(mensajeParaUsuario(e)));
  };

  const enCurso = d ? activo(d.estado) : false;
  const completado = d?.estado === "COMPLETED";

  return (
    <Panel data-tour="proceso" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-semibold text-lg">{titulo ?? "Seguimiento y resultados"}</h2>
          <p className="text-xs text-zinc-500">
            {subtitulo ??
              "Revisa el avance en vivo y reproduce o descarga tu producción terminada."}
          </p>
        </div>
        {lista.length > 0 && (
          <div className="w-full sm:w-80">
            <Selector
              etiqueta="Proceso"
              value={id ?? ""}
              onChange={(e) => setElegido(e.target.value)}
            >
              {lista.map((x) => (
                <option key={x.id} value={x.id}>
                  {tipoTexto(x.tipo)} · {estadoTexto(x.estado)} ·{" "}
                  {new Date(x.creado_en).toLocaleString()}
                </option>
              ))}
            </Selector>
          </div>
        )}
      </div>

      {lista.length > 1 && (
        <div className="flex flex-wrap gap-2" aria-label="Producciones recientes">
          {lista.slice(0, 5).map((x) => {
            const actual = x.id === id;
            return (
              <button
                key={x.id}
                type="button"
                onClick={() => setElegido(x.id)}
                className={
                  "inline-flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs transition " +
                  (actual
                    ? "border-brand-500 bg-brand-500/15 text-zinc-900 dark:text-white font-semibold"
                    : "border-zinc-200 dark:border-zinc-800 text-zinc-600 dark:text-zinc-400 hover:border-zinc-300 dark:hover:border-zinc-700")
                }
              >
                <span
                  className={"h-2 w-2 rounded-full shrink-0 " + puntoEstado(x.estado)}
                  aria-hidden="true"
                />
                <span>{tipoTexto(x.tipo)}</span>
                <span className="text-[11px] opacity-70 tabular-nums">
                  {new Date(x.creado_en).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </span>
              </button>
            );
          })}
        </div>
      )}

      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {lista.length === 0 && (
          <p className="text-sm text-zinc-500">
            Aún no hay procesos en este módulo. Lanza una producción arriba para ver aquí el
            resultado.
          </p>
        )}
      </ResultadoConsulta>

      {id && (
        <ResultadoConsulta pendiente={p.isPending} error={p.error}>
          {d && (
            <div className="space-y-4 pt-2 border-t border-zinc-200/80 dark:border-zinc-800">
              {/* Barra de estado limpia y moderna */}
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Insignia
                      tono={
                        completado
                          ? "exito"
                          : d.estado === "FAILED"
                            ? "error"
                            : d.estado === "WAITING_USER"
                              ? "aviso"
                              : "marca"
                      }
                    >
                      {estadoTexto(d.estado)}
                    </Insignia>
                    <span className="text-sm font-medium text-zinc-700 dark:text-zinc-200">
                      {tipoTexto(d.tipo)}
                    </span>
                    {enCurso && d.etapa_actual && (
                      <span className="text-xs text-zinc-500">
                        · {etapaTexto(d.etapa_actual)}
                        {d.posicion_cola != null ? ` · Posición ${d.posicion_cola}` : ""}
                        {d.tiempo_estimado_segundos != null
                          ? ` · ≈ ${d.tiempo_estimado_segundos} s`
                          : ""}
                      </span>
                    )}
                  </div>
                  <span className="text-sm font-semibold tabular-nums">
                    {Math.round(d.progreso)}%
                  </span>
                </div>

                <div
                  role="progressbar"
                  aria-valuenow={Math.round(d.progreso)}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  className="h-2.5 w-full rounded-full bg-zinc-200 dark:bg-zinc-800 overflow-hidden"
                >
                  <div
                    className={
                      "h-full rounded-full transition-all duration-300 " +
                      (d.estado === "FAILED"
                        ? "bg-red-500"
                        : d.estado === "WAITING_USER"
                          ? "bg-amber-500"
                          : "bg-brand-500") +
                      (d.estado === "PROCESSING" ? " animate-pulse" : "")
                    }
                    style={{
                      width: `${Math.min(100, Math.max(completado ? 100 : 2, d.progreso))}%`,
                    }}
                  />
                </div>
              </div>

              {d.estado === "PENDING" && cola.data && !cola.data.ia_disponible && (
                <Aviso>
                  Esperando conexión con tu IA local (GPU). En cuanto ejecutes{" "}
                  <code className="font-mono text-xs">ia-local/conectar-gpu-aws.ps1</code> en tu PC,
                  este proceso arrancará automáticamente sin perder su lugar en la cola.
                </Aviso>
              )}

              {d.mensaje_error && <Aviso tono="error">{d.mensaje_error}</Aviso>}
              {error && <Aviso tono="error">{error}</Aviso>}

              {/* Si ya terminó, el resultado final es protagonista arriba */}
              {completado && !ocultarResultadosEnTipos?.includes(d.tipo) && (
                <ResultadosProceso proceso={d} />
              )}

              {/* Revisiones interactivas (letra, guion, rostros) */}
              {revision?.(d)}

              {/* Etapas: cuando está en curso se muestran detalladas; al terminar, plegadas en chips */}
              {d.etapas?.length > 0 &&
                (completado ? (
                  <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 px-3.5 py-2.5">
                    <summary className="cursor-pointer text-xs font-medium text-zinc-600 dark:text-zinc-400 flex flex-wrap items-center gap-2 select-none">
                      <ListChecks size={14} className="text-emerald-500" aria-hidden="true" />
                      <span>Ver resumen de etapas ({d.etapas.length} completadas)</span>
                    </summary>
                    <ol className="mt-3 space-y-1.5">
                      {d.etapas.map((e) => (
                        <li
                          key={e.orden}
                          className="flex items-center justify-between gap-3 text-xs py-1.5 border-t border-zinc-200/70 dark:border-zinc-800/80"
                        >
                          <span className="flex items-center gap-2 min-w-0">
                            <IconoEtapa estado={e.estado} />
                            <span className="font-medium text-zinc-700 dark:text-zinc-200">
                              {etapaTexto(e.nombre)}
                            </span>
                            {e.mensaje && (
                              <span className="text-zinc-500 truncate">— {e.mensaje}</span>
                            )}
                          </span>
                          <span className="text-zinc-500 shrink-0">
                            {estadoTexto(e.estado)} {Math.round(e.progreso)}%
                          </span>
                        </li>
                      ))}
                    </ol>
                  </details>
                ) : (
                  <ol className="space-y-1.5 rounded-xl border border-zinc-200 dark:border-zinc-800 p-3 bg-zinc-50/60 dark:bg-zinc-950/40">
                    {d.etapas.map((e) => (
                      <li
                        key={e.orden}
                        className="flex items-center justify-between gap-3 text-sm py-1.5 border-b last:border-b-0 border-zinc-200/70 dark:border-zinc-800/80"
                      >
                        <span className="flex items-center gap-2 min-w-0">
                          <IconoEtapa estado={e.estado} />
                          <span className="font-medium">{etapaTexto(e.nombre)}</span>
                          {e.mensaje && (
                            <span className="text-xs text-zinc-500 truncate">— {e.mensaje}</span>
                          )}
                        </span>
                        <span className="text-xs text-zinc-500 shrink-0 tabular-nums">
                          {estadoTexto(e.estado)} {Math.round(e.progreso)}%
                        </span>
                      </li>
                    ))}
                  </ol>
                ))}

              {!completado && <ResultadosProceso proceso={d} />}

              <div className="flex flex-wrap gap-2">
                {enCurso && (
                  <Boton variante="secundario" onClick={() => setCancelarId(d.id)}>
                    Cancelar
                  </Boton>
                )}
                {["FAILED", "CANCELLED"].includes(d.estado) && (
                  <Boton onClick={() => actuar(() => reintentar.mutateAsync(d.id))}>
                    <RotateCcw size={14} aria-hidden="true" /> Reintentar
                  </Boton>
                )}
                {d.estado === "WAITING_USER" && !revision && (
                  <Boton onClick={() => actuar(() => aprobar.mutateAsync(d.id))}>
                    Aprobar y continuar
                  </Boton>
                )}
              </div>
            </div>
          )}
        </ResultadoConsulta>
      )}

      <DialogoConfirmacion
        abierto={Boolean(cancelarId)}
        titulo="Cancelar proceso"
        mensaje="¿Seguro que quieres detener este proceso? Podrás reintentarlo después desde aquí."
        textoConfirmar="Sí, cancelar"
        ocupado={cancelar.isPending}
        alCancelar={() => setCancelarId(null)}
        alConfirmar={async () => {
          if (!cancelarId) return;
          try {
            await cancelar.mutateAsync(cancelarId);
            toast.info("Proceso cancelado");
          } catch (e) {
            setError(mensajeParaUsuario(e));
          } finally {
            setCancelarId(null);
          }
        }}
      />
    </Panel>
  );
}
