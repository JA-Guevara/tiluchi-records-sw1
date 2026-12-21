import type { ReactNode } from "react";
import { Boton } from "./Boton";

/** UI-04: estado vacío claro con explicación y botón de primera acción. */
export function EstadoVacio({
  icono,
  titulo,
  descripcion,
  textoAccion,
  alAccionar,
}: {
  icono?: ReactNode;
  titulo: string;
  descripcion: string;
  textoAccion?: string;
  alAccionar?: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-zinc-300 dark:border-zinc-700 bg-zinc-50/70 dark:bg-zinc-900/40 px-6 py-10 text-center space-y-3">
      {icono && (
        <div className="rounded-2xl bg-brand-50 dark:bg-brand-500/10 p-3 text-brand-600 dark:text-brand-400">
          {icono}
        </div>
      )}
      <div className="space-y-1 max-w-md">
        <h3 className="text-base font-semibold text-zinc-900 dark:text-zinc-100">{titulo}</h3>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">{descripcion}</p>
      </div>
      {textoAccion && alAccionar && (
        <Boton onClick={alAccionar} className="mt-1">
          {textoAccion}
        </Boton>
      )}
    </div>
  );
}
