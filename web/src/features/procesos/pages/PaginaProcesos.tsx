import { useParams, useSearchParams } from "react-router";
import { Encabezado, Panel, ResultadoConsulta } from "@/shared/ui";
import { ProcesoPanel } from "../components/ProcesoPanel";
import { useCola } from "../api/procesos";
export function PaginaProcesos() {
  const id = useParams().proyectoId ?? "";
  const [params] = useSearchParams();
  const seleccionado = params.get("proceso") ?? undefined;
  const cola = useCola();
  return (
    <section className="space-y-4">
      <Encabezado titulo="Procesos" />
      <Panel>
        <ResultadoConsulta pendiente={cola.isPending} error={cola.error}>
          {cola.data && (
            <>
              <p className="font-medium">
                Cola: {cola.data.pendientes} pendientes · GPU{" "}
                {cola.data.gpu_ocupada ? "ocupada" : "disponible"} · IA{" "}
                {cola.data.ia_disponible ? "conectada" : "sin conexión"}
              </p>
              <p className="text-sm text-zinc-500 mt-2">{cola.data.detalle}</p>
            </>
          )}
        </ResultadoConsulta>
      </Panel>
      <ProcesoPanel key={seleccionado} proyectoId={id} seleccion={seleccionado} />
    </section>
  );
}
