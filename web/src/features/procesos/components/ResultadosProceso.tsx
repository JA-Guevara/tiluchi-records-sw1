import { useArchivos, VistaActivo } from "@/features/archivos";
import type { Dto } from "@/shared/api/tipos";
function recolectar(v: unknown, ids: Set<string>) {
  if (typeof v === "string") ids.add(v);
  else if (Array.isArray(v)) v.forEach((x) => recolectar(x, ids));
  else if (v && typeof v === "object") Object.values(v).forEach((x) => recolectar(x, ids));
}
export function ResultadosProceso({ proceso }: { proceso: Dto<"ProcesoDetalleSalida"> }) {
  const q = useArchivos(proceso.proyecto_id);
  const ids = new Set<string>();
  recolectar(proceso.resultado, ids);
  const archivos = q.data?.filter((a) => ids.has(a.id) && a.estado === "READY") ?? [];
  return archivos.length ? (
    <div className="grid gap-3 md:grid-cols-2">
      {archivos.map((a) => (
        <div key={a.id} className="border border-zinc-200 dark:border-zinc-700 rounded-lg p-3">
          <p className="font-medium break-all text-sm mb-2">{a.nombre_archivo}</p>
          <VistaActivo id={a.id} mime={a.tipo_mime} nombre={a.nombre_archivo} />
        </div>
      ))}
    </div>
  ) : null;
}
