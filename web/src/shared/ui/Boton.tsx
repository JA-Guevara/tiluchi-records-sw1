import type { ButtonHTMLAttributes } from "react";
import { Loader2 } from "lucide-react";
import { cn } from "@/shared/lib/clases";

const VARIANTES = {
  primario:
    "bg-brand-500 text-zinc-950 font-semibold shadow-[0_0_24px_-6px] shadow-brand-500/60 hover:bg-brand-400 hover:shadow-brand-400/70",
  secundario:
    "border border-zinc-300 bg-white hover:border-brand-500 hover:text-brand-600 dark:border-zinc-700 dark:bg-zinc-900 dark:hover:border-brand-500 dark:hover:text-brand-400",
  peligro: "bg-red-600 text-white hover:bg-red-500",
} as const;

export interface PropsBoton extends ButtonHTMLAttributes<HTMLButtonElement> {
  variante?: keyof typeof VARIANTES;
  cargando?: boolean;
}

export function Boton({
  variante = "primario",
  cargando = false,
  disabled,
  className,
  type = "button",
  children,
  ...resto
}: PropsBoton) {
  return (
    <button
      type={type}
      disabled={disabled || cargando}
      aria-busy={cargando || undefined}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition duration-200 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none",
        VARIANTES[variante],
        className,
      )}
      {...resto}
    >
      {cargando && <Loader2 size={15} className="animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}
