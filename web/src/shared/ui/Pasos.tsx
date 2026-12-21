import { Check } from "lucide-react";
import { cn } from "@/shared/lib/clases";

/** Barra de pasos reutilizable para asistentes (Karaoke, Videoclip, Reemplazo facial). */
export function Pasos({
  pasos,
  actual,
  alCambiar,
}: {
  pasos: readonly string[];
  actual: number;
  alCambiar?: (indice: number) => void;
}) {
  return (
    <ol className="flex flex-wrap items-center gap-2" aria-label="Pasos del proceso">
      {pasos.map((nombre, i) => {
        const completado = i < actual;
        const activo = i === actual;
        const clickable = Boolean(alCambiar && i <= actual);
        return (
          <li key={nombre} className="flex items-center gap-2">
            <button
              type="button"
              disabled={!clickable}
              onClick={() => clickable && alCambiar?.(i)}
              aria-current={activo ? "step" : undefined}
              className={cn(
                "flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium transition",
                activo
                  ? "bg-brand-500 text-zinc-950 font-semibold"
                  : completado
                    ? "bg-brand-100 text-brand-800 dark:bg-brand-500/15 dark:text-brand-300 hover:brightness-110"
                    : "bg-zinc-100 text-zinc-500 dark:bg-zinc-800/80 dark:text-zinc-400",
              )}
            >
              <span className="flex h-5 w-5 items-center justify-center rounded-full bg-black/10 text-[11px] font-bold">
                {completado ? <Check size={12} aria-hidden="true" /> : i + 1}
              </span>
              {nombre}
            </button>
          </li>
        );
      })}
    </ol>
  );
}

/** Tarjeta visual seleccionable (evita <select> con jerga técnica). */
export function TarjetaOpcion({
  titulo,
  descripcion,
  detalle,
  seleccionada,
  deshabilitada = false,
  alElegir,
}: {
  titulo: string;
  descripcion: string;
  detalle?: string;
  seleccionada: boolean;
  deshabilitada?: boolean;
  alElegir: () => void;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={seleccionada}
      disabled={deshabilitada}
      onClick={alElegir}
      className={cn(
        "w-full text-left rounded-2xl border p-3.5 transition space-y-1",
        seleccionada
          ? "border-brand-500 bg-brand-50/70 dark:bg-brand-500/10 ring-2 ring-brand-500/30"
          : "border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 hover:border-brand-400",
        deshabilitada && "opacity-50 cursor-not-allowed",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold text-sm text-zinc-900 dark:text-zinc-100">{titulo}</span>
        {detalle && <span className="text-[11px] text-zinc-500 dark:text-zinc-400">{detalle}</span>}
      </div>
      <p className="text-xs text-zinc-600 dark:text-zinc-400">{descripcion}</p>
    </button>
  );
}
