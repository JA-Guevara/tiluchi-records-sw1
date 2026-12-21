import type { HTMLAttributes } from "react";
import { cn } from "@/shared/lib/clases";

export function Panel({ className, ...resto }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "animate-aparecer rounded-2xl border border-zinc-200 bg-white p-5 shadow-xs transition-colors hover:border-zinc-300 dark:border-zinc-800 dark:bg-zinc-900/80 dark:hover:border-brand-900",
        className,
      )}
      {...resto}
    />
  );
}
