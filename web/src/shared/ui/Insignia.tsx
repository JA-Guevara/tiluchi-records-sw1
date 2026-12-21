import type { ReactNode } from "react";
import { cn } from "@/shared/lib/clases";

const TONOS = {
  neutro: "bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300",
  marca: "bg-brand-100 text-brand-800 dark:bg-brand-500/15 dark:text-brand-300",
  exito: "bg-emerald-100 text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-300",
  aviso: "bg-amber-100 text-amber-900 dark:bg-amber-500/15 dark:text-amber-300",
  error: "bg-red-100 text-red-800 dark:bg-red-500/15 dark:text-red-300",
} as const;

export function Insignia({
  tono = "neutro",
  children,
  className,
}: {
  tono?: keyof typeof TONOS;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium",
        TONOS[tono],
        className,
      )}
    >
      {children}
    </span>
  );
}
