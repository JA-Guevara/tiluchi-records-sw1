import { useEffect, useMemo } from "react";
import { Link } from "react-router";
import { useArchivos, type TipoActivo } from "../api/archivos";
import { etiquetaTipoActivo, formatearDuracion, formatearTamano } from "../model/etiquetas";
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
  const opciones = useMemo(
    () => (q.data ?? []).filter((a) => (!tipos || tipos.includes(a.tipo)) && a.estado === "READY"),
    [q.data, tipos],
  );

  // Auto-seleccionar cuando solo hay 1 archivo compatible para evitar clics repetitivos.
  useEffect(() => {
    if (seleccion === "" && cambiar && opciones.length === 1) {
      cambiar(opciones[0].id);
    }
  }, [seleccion, cambiar, opciones]);

  const valorDefecto = valor || (opciones.length === 1 ? opciones[0].id : "");
  const activoElegido =
    seleccion !== undefined
      ? opciones.find((a) => a.id === seleccion)
      : opciones.find((a) => a.id === valorDefecto);

  return (
    <div className="space-y-1.5">
      <Selector
        name={nombre}
        etiqueta={etiqueta}
        required={requerido}
        key={`${q.isPending ? "cargando" : "cargado"}-${opciones.length === 1 ? opciones[0].id : "n"}`}
        {...(seleccion !== undefined
          ? {
              value: seleccion,
              onChange: (e: React.ChangeEvent<HTMLSelectElement>) => cambiar?.(e.target.value),
            }
          : { defaultValue: valorDefecto })}
      >
        <option value="">
          {q.isLoading
            ? "Cargando archivos..."
            : opciones.length === 0
              ? "Sin archivos compatibles"
              : "Seleccionar archivo"}
        </option>
        {opciones.map((a) => (
          <option key={a.id} value={a.id}>
            {a.nombre_archivo}
          </option>
        ))}
      </Selector>

      {activoElegido && (
        <p className="text-xs text-zinc-500">
          {etiquetaTipoActivo(activoElegido.tipo)} · {formatearTamano(activoElegido.tamano_bytes)}
          {formatearDuracion(activoElegido.duracion_segundos)
            ? ` · ${formatearDuracion(activoElegido.duracion_segundos)}`
            : ""}
        </p>
      )}

      {!q.isPending && opciones.length === 0 && (
        <p className="text-xs text-amber-700 dark:text-amber-300 flex flex-wrap items-center gap-1.5">
          <span>Aún no tienes un archivo compatible en este proyecto.</span>
          <Link
            to="../archivos"
            className="font-semibold text-brand-600 dark:text-brand-400 hover:underline"
          >
            Subir archivo →
          </Link>
        </p>
      )}
    </div>
  );
}
