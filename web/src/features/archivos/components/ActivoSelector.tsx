import { useArchivos, type TipoActivo } from "../api/archivos";
import { Selector } from "@/shared/ui";
export function ActivoSelector({
  proyectoId,
  nombre,
  etiqueta,
  tipos,
  requerido = true,
  valor,
  seleccion,
  cambiar,
}: {
  proyectoId: string;
  nombre: string;
  etiqueta: string;
  tipos?: TipoActivo[];
  requerido?: boolean;
  valor?: string;
  seleccion?: string;
  cambiar?: (v: string) => void;
}) {
  const q = useArchivos(proyectoId);
  return (
    <Selector
      name={nombre}
      etiqueta={etiqueta}
      required={requerido}
      key={q.isPending ? "cargando" : "cargado"}
      {...(seleccion !== undefined
        ? {
            value: seleccion,
            onChange: (e: React.ChangeEvent<HTMLSelectElement>) => cambiar?.(e.target.value),
          }
        : { defaultValue: valor || "" })}
    >
      <option value="">{q.isLoading ? "Cargando archivos..." : "Seleccionar archivo"}</option>
      {q.data
        ?.filter((a) => (!tipos || tipos.includes(a.tipo)) && a.estado === "READY")
        .map((a) => (
          <option key={a.id} value={a.id}>
            {a.nombre_archivo}
          </option>
        ))}
    </Selector>
  );
}
