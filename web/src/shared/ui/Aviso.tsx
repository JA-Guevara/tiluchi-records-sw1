import type { ReactNode } from "react";
import { cn } from "@/shared/lib/clases";

const TONOS = {
  info: "border-sky-200 bg-sky-50 text-sky-900 dark:border-sky-900 dark:bg-sky-950 dark:text-sky-100",
  exito:
    "border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-100",
  error:
    "border-red-200 bg-red-50 text-red-900 dark:border-red-900 dark:bg-red-950 dark:text-red-100",
} as const;

export function Aviso({
  tono = "info",
  children,
}: {
  tono?: keyof typeof TONOS;
  children: ReactNode;
}) {
  return (
    <div
      role={tono === "error" ? "alert" : "status"}
      className={cn("animate-aparecer rounded-xl border px-4 py-3 text-sm", TONOS[tono])}
    >
      {children}
    </div>
  );
}
