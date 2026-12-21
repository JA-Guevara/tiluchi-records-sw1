import { ResultadosProceso } from "./ResultadosProceso";
import { useState, type ReactNode } from "react";
import {
  useAprobar,
  useCancelar,
  useCola,
  useProceso,
  useProcesos,
  useReintentar,
} from "../api/procesos";
import { activo, estadoTexto, tipoTexto } from "../model/estado";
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
export function ProcesoPanel({
  proyectoId,
  tipos,
  seleccion,
  revision,
}: {
  proyectoId: string;
  tipos?: string[];
  seleccion?: string;
  revision?: (proceso: Dto<"ProcesoDetalleSalida">) => ReactNode;
}) {
  const q = useProcesos(proyectoId);
  const cola = useCola();
  const [elegido, setElegido] = useState("");
  const [cancelarId, setCancelarId] = useState<string | null>(null);
  const toast = useToast();
  const lista = q.data?.filter((p) => !tipos || tipos.includes(p.tipo)) ?? [];
  const id = elegido || seleccion || lista[0]?.id;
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
  return (
    <Panel data-tour="proceso">
      <h2 className="font-semibold text-lg mb-3">Seguimiento de procesos</h2>
      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {lista.length === 0 ? (
          <p className="text-sm text-zinc-500">Aún no hay procesos.</p>
        ) : (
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
        )}
      </ResultadoConsulta>
      {id && (
        <ResultadoConsulta pendiente={p.isPending} error={p.error}>
          {d && (
            <div className="mt-4 space-y-3">
              <div className="flex justify-between items-center">
                <Insignia
                  tono={
                    d.estado === "COMPLETED"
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
                <span className="text-sm font-semibold">{Math.round(d.progreso)}%</span>
              </div>
              <progress max={100} value={d.progreso} className="w-full accent-brand-600" />
              <p className="text-sm text-zinc-500">
                {d.etapa_actual ?? ""}
                {d.posicion_cola != null ? " · Posición " + d.posicion_cola : ""}
                {d.tiempo_estimado_segundos != null
                  ? " · Estimado " + d.tiempo_estimado_segundos + " s"
                  : ""}
              </p>
              {d.estado === "PENDING" && cola.data && !cola.data.ia_disponible && (
                <Aviso>
                  Esperando conexión con tu IA local (GPU). En cuanto ejecutes{" "}
                  <code className="font-mono text-xs">ia-local/conectar-gpu-aws.ps1</code> en tu PC,
                  este proceso arrancará automáticamente sin perder su lugar en la cola.
                </Aviso>
              )}
              {d.etapas?.length > 0 && (
                <ol className="space-y-2">
                  {d.etapas.map((e) => (
                    <li
                      key={e.orden}
                      className="flex items-center justify-between gap-3 text-sm border-b border-zinc-200 dark:border-zinc-800 py-2"
                    >
                      <span>
                        {e.nombre} {e.mensaje && " - " + e.mensaje}
                      </span>
                      <span>
                        {estadoTexto(e.estado)} {Math.round(e.progreso)}%
                      </span>
                    </li>
                  ))}
                </ol>
              )}
              {d.mensaje_error && <Aviso tono="error">{d.mensaje_error}</Aviso>}
              <div className="flex flex-wrap gap-2">
                {activo(d.estado) && (
                  <Boton variante="secundario" onClick={() => setCancelarId(d.id)}>
                    Cancelar
                  </Boton>
                )}
                {["FAILED", "CANCELLED"].includes(d.estado) && (
                  <Boton onClick={() => actuar(() => reintentar.mutateAsync(d.id))}>
                    Reintentar
                  </Boton>
                )}
                {d.estado === "WAITING_USER" && !revision && (
                  <Boton onClick={() => actuar(() => aprobar.mutateAsync(d.id))}>
                    Aprobar y continuar
                  </Boton>
                )}
              </div>
              {error && <Aviso tono="error">{error}</Aviso>}
              {revision?.(d)}
              <ResultadosProceso proceso={d} />
              {d.estado === "COMPLETED" && (
                <p className="text-sm">
                  Proceso finalizado. Consulta los archivos generados en la biblioteca.
                </p>
              )}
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
