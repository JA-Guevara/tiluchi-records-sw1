import type { ReactNode } from "react";
export function Encabezado({
  titulo,
  descripcion,
  acciones,
}: {
  titulo: string;
  descripcion?: string;
  acciones?: ReactNode;
}) {
  return (
    <header className="animate-aparecer flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">{titulo}</h1>
        <div className="mt-2 h-1 w-12 rounded-full bg-gradient-to-r from-brand-400 to-brand-700" />
        {descripcion && (
          <p className="mt-2 text-sm text-zinc-500 dark:text-zinc-400">{descripcion}</p>
        )}
      </div>
      {acciones}
    </header>
  );
}
