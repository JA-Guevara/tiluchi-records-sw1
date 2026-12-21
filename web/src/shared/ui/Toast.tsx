import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { CheckCircle2, Info, AlertCircle, X } from "lucide-react";

export type TonoToast = "exito" | "error" | "info";

interface ElementoToast {
  id: number;
  tono: TonoToast;
  titulo: string;
  detalle?: string;
}

interface ValorToast {
  mostrar: (tono: TonoToast, titulo: string, detalle?: string) => void;
  exito: (titulo: string, detalle?: string) => void;
  error: (titulo: string, detalle?: string) => void;
  info: (titulo: string, detalle?: string) => void;
}

const ContextoToast = createContext<ValorToast>({
  mostrar: () => undefined,
  exito: () => undefined,
  error: () => undefined,
  info: () => undefined,
});

const ESTILOS: Record<TonoToast, string> = {
  exito:
    "border-brand-300 border-l-4 border-l-brand-500 bg-brand-50 text-brand-950 dark:border-brand-800 dark:border-l-brand-400 dark:bg-zinc-900 dark:text-brand-200",
  error:
    "border-red-300 border-l-4 border-l-red-500 bg-red-50 text-red-950 dark:border-red-800 dark:border-l-red-500 dark:bg-zinc-900 dark:text-red-200",
  info: "border-zinc-300 border-l-4 border-l-brand-500 bg-white text-zinc-900 dark:border-zinc-700 dark:border-l-brand-400 dark:bg-zinc-900 dark:text-zinc-100",
};

/** UI-02 y NOT-05: toasts globales anclados arriba a la derecha (no tapan la burbuja). */
export function ProveedorToast({ children }: { children: ReactNode }) {
  const [lista, setLista] = useState<ElementoToast[]>([]);

  const quitar = useCallback((id: number) => {
    setLista((actual) => actual.filter((item) => item.id !== id));
  }, []);

  const mostrar = useCallback(
    (tono: TonoToast, titulo: string, detalle?: string) => {
      const id = Date.now() + Math.floor(Math.random() * 1000);
      setLista((actual) => [...actual.slice(-3), { id, tono, titulo, detalle }]);
      window.setTimeout(() => quitar(id), tono === "error" ? 6500 : 4200);
    },
    [quitar],
  );

  const valor = useMemo<ValorToast>(
    () => ({
      mostrar,
      exito: (titulo, detalle) => mostrar("exito", titulo, detalle),
      error: (titulo, detalle) => mostrar("error", titulo, detalle),
      info: (titulo, detalle) => mostrar("info", titulo, detalle),
    }),
    [mostrar],
  );

  return (
    <ContextoToast.Provider value={valor}>
      {children}
      <div
        aria-live="polite"
        aria-atomic="false"
        className="pointer-events-none fixed top-20 right-4 z-50 flex w-full max-w-sm flex-col gap-2"
      >
        {lista.map((t) => (
          <div
            key={t.id}
            role={t.tono === "error" ? "alert" : "status"}
            className={`pointer-events-auto flex items-start gap-2.5 rounded-xl border p-3.5 text-sm shadow-lg animate-aparecer ${ESTILOS[t.tono]}`}
          >
            {t.tono === "exito" && (
              <CheckCircle2
                size={18}
                className="mt-0.5 shrink-0 text-brand-500"
                aria-hidden="true"
              />
            )}
            {t.tono === "error" && (
              <AlertCircle size={18} className="mt-0.5 shrink-0 text-red-500" aria-hidden="true" />
            )}
            {t.tono === "info" && (
              <Info size={18} className="mt-0.5 shrink-0 text-brand-500" aria-hidden="true" />
            )}
            <div className="flex-1 min-w-0">
              <p className="font-medium leading-snug">{t.titulo}</p>
              {t.detalle && <p className="mt-0.5 text-xs opacity-80">{t.detalle}</p>}
            </div>
            <button
              type="button"
              onClick={() => quitar(t.id)}
              aria-label="Cerrar notificación"
              className="rounded p-0.5 opacity-60 hover:opacity-100"
            >
              <X size={15} />
            </button>
          </div>
        ))}
      </div>
    </ContextoToast.Provider>
  );
}

export function useToast(): ValorToast {
  return useContext(ContextoToast);
}
