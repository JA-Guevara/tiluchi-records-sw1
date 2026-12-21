import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { AlertTriangle, X } from "lucide-react";
import { Boton } from "./Boton";
import { CAMPO } from "./Formulario";

export interface PropsDialogo {
  abierto: boolean;
  titulo: string;
  descripcion?: string;
  alCerrar: () => void;
  children: ReactNode;
  ancho?: "sm" | "md" | "lg";
}

const ANCHOS = {
  sm: "max-w-md",
  md: "max-w-lg",
  lg: "max-w-2xl",
} as const;

/** Diálogo modal accesible (WCAG 2.2 AA): rol dialog, cierre con Escape y foco inicial. */
export function Dialogo({
  abierto,
  titulo,
  descripcion,
  alCerrar,
  children,
  ancho = "md",
}: PropsDialogo) {
  const idTitulo = useId();
  const idDesc = useId();
  const panelRef = useRef<HTMLDivElement>(null);
  const alCerrarRef = useRef(alCerrar);

  useEffect(() => {
    alCerrarRef.current = alCerrar;
  }, [alCerrar]);

  useEffect(() => {
    if (!abierto) return;
    const anterior = document.activeElement as HTMLElement | null;
    panelRef.current?.focus();
    const alTecla = (e: KeyboardEvent) => {
      if (e.key === "Escape") alCerrarRef.current();
    };
    document.addEventListener("keydown", alTecla);
    return () => {
      document.removeEventListener("keydown", alTecla);
      anterior?.focus?.();
    };
  }, [abierto]);

  if (!abierto) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-xs p-4 animate-aparecer"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) alCerrar();
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        aria-describedby={descripcion ? idDesc : undefined}
        tabIndex={-1}
        className={`w-full ${ANCHOS[ancho]} rounded-2xl border border-zinc-200 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-6 shadow-2xl space-y-4 focus:outline-none`}
      >
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1">
            <h2 id={idTitulo} className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
              {titulo}
            </h2>
            {descripcion && (
              <p id={idDesc} className="text-sm text-zinc-600 dark:text-zinc-400">
                {descripcion}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={alCerrar}
            aria-label="Cerrar diálogo"
            className="rounded-lg p-1.5 text-zinc-500 hover:bg-zinc-100 dark:hover:bg-zinc-800 hover:text-zinc-900 dark:hover:text-zinc-100"
          >
            <X size={18} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export interface PropsDialogoConfirmacion {
  abierto: boolean;
  titulo: string;
  mensaje: string;
  detalles?: string[];
  textoConfirmar?: string;
  textoCancelar?: string;
  peligroso?: boolean;
  palabraConfirmacion?: string;
  ocupado?: boolean;
  alConfirmar: () => void | Promise<void>;
  alCancelar: () => void;
}

/** UI-01 y ACC-08: diálogo de confirmación propio que reemplaza el diálogo nativo del navegador. */
export function DialogoConfirmacion({
  abierto,
  titulo,
  mensaje,
  detalles,
  textoConfirmar = "Confirmar",
  textoCancelar = "Cancelar",
  peligroso = true,
  palabraConfirmacion,
  ocupado = false,
  alConfirmar,
  alCancelar,
}: PropsDialogoConfirmacion) {
  const [escrito, setEscrito] = useState("");
  const habilitado =
    !ocupado &&
    (!palabraConfirmacion ||
      escrito.trim().toUpperCase() === palabraConfirmacion.trim().toUpperCase());

  const cerrar = () => {
    setEscrito("");
    alCancelar();
  };

  return (
    <Dialogo abierto={abierto} titulo={titulo} alCerrar={cerrar} ancho="sm">
      <div className="space-y-3">
        <div className="flex gap-3 items-start">
          {peligroso && (
            <span className="mt-0.5 shrink-0 rounded-full bg-red-100 dark:bg-red-950/70 p-2 text-red-600 dark:text-red-400">
              <AlertTriangle size={18} aria-hidden="true" />
            </span>
          )}
          <p className="text-sm text-zinc-700 dark:text-zinc-300 leading-relaxed">{mensaje}</p>
        </div>
        {detalles && detalles.length > 0 && (
          <ul className="list-disc pl-5 text-xs text-zinc-600 dark:text-zinc-400 space-y-1 rounded-xl bg-zinc-50 dark:bg-zinc-950/60 p-3 border border-zinc-200 dark:border-zinc-800">
            {detalles.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
        )}
        {palabraConfirmacion && (
          <label className="block space-y-1.5 text-sm">
            <span className="text-zinc-700 dark:text-zinc-300">
              Escribe <strong>{palabraConfirmacion}</strong> para confirmar:
            </span>
            <input
              type="text"
              value={escrito}
              onChange={(e) => setEscrito(e.target.value)}
              placeholder={palabraConfirmacion}
              autoComplete="off"
              className={CAMPO}
            />
          </label>
        )}
      </div>
      <div className="flex flex-wrap justify-end gap-2 pt-2">
        <Boton variante="secundario" onClick={cerrar} disabled={ocupado}>
          {textoCancelar}
        </Boton>
        <Boton
          variante={peligroso ? "peligro" : "primario"}
          disabled={!habilitado}
          cargando={ocupado}
          onClick={() => {
            setEscrito("");
            void alConfirmar();
          }}
        >
          {textoConfirmar}
        </Boton>
      </div>
    </Dialogo>
  );
}
