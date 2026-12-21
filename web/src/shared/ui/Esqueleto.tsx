import { cn } from "@/shared/lib/clases";

/** UI-03: bloque esqueleto con la forma del contenido para evitar saltos visuales (CLS). */
export function Esqueleto({ className }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={cn("animate-pulse rounded-xl bg-zinc-200/80 dark:bg-zinc-800/80", className)}
    />
  );
}

export function EsqueletoLista({ filas = 3 }: { filas?: number }) {
  return (
    <div className="space-y-3" role="status" aria-label="Cargando contenido">
      {Array.from({ length: filas }, (_, idx) => (
        <div
          key={idx}
          className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4 space-y-2.5"
        >
          <Esqueleto className="h-4 w-1/3" />
          <Esqueleto className="h-3 w-2/3" />
        </div>
      ))}
    </div>
  );
}
