import {
  useId,
  useState,
  type FormEvent,
  type ReactNode,
  type InputHTMLAttributes,
  type SelectHTMLAttributes,
} from "react";
import { Eye, EyeOff } from "lucide-react";
import { mensajeParaUsuario } from "@/shared/api/errores";
import { cn } from "@/shared/lib/clases";
import { Aviso } from "./Aviso";
import { Boton } from "./Boton";

export const CAMPO =
  "w-full rounded-xl border border-zinc-300 bg-white px-3.5 py-2.5 text-sm transition placeholder:text-zinc-400 focus:border-brand-500 focus:outline-none focus:ring-4 focus:ring-brand-500/15 dark:border-zinc-700 dark:bg-zinc-900 dark:focus:border-brand-400";

export function Campo({
  etiqueta,
  ayuda,
  error,
  type,
  className,
  onBlur,
  ...resto
}: InputHTMLAttributes<HTMLInputElement> & {
  etiqueta: string;
  ayuda?: string;
  error?: string;
}) {
  const idAyuda = useId();
  const idError = useId();
  const [visible, setVisible] = useState(false);
  const [errorNativo, setErrorNativo] = useState("");
  const esPassword = type === "password";
  const mensajeError = error || errorNativo;
  const desc =
    [ayuda ? idAyuda : "", mensajeError ? idError : ""].filter(Boolean).join(" ") || undefined;

  return (
    <label className="block space-y-1.5 text-sm font-medium">
      <span className="text-zinc-700 dark:text-zinc-300">{etiqueta}</span>
      <div className="relative">
        <input
          {...resto}
          type={esPassword && visible ? "text" : type}
          aria-invalid={Boolean(mensajeError) || undefined}
          aria-describedby={desc}
          onBlur={(e) => {
            setErrorNativo(e.currentTarget.validity.valid ? "" : e.currentTarget.validationMessage);
            onBlur?.(e);
          }}
          onInput={(e) => {
            if (errorNativo && e.currentTarget.validity.valid) setErrorNativo("");
          }}
          className={cn(
            CAMPO,
            esPassword && "pr-10",
            mensajeError && "border-red-500 focus:border-red-500 focus:ring-red-500/20",
            className,
          )}
        />
        {esPassword && (
          <button
            type="button"
            tabIndex={-1}
            onClick={() => setVisible((v) => !v)}
            aria-label={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
            className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1 text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200"
          >
            {visible ? (
              <EyeOff size={16} aria-hidden="true" />
            ) : (
              <Eye size={16} aria-hidden="true" />
            )}
          </button>
        )}
      </div>
      {ayuda && !mensajeError && (
        <span id={idAyuda} className="block text-xs font-normal text-zinc-500 dark:text-zinc-400">
          {ayuda}
        </span>
      )}
      {mensajeError && (
        <span
          id={idError}
          role="alert"
          className="block text-xs font-normal text-red-600 dark:text-red-400"
        >
          {mensajeError}
        </span>
      )}
    </label>
  );
}

export function Selector({
  etiqueta,
  ayuda,
  children,
  ...resto
}: SelectHTMLAttributes<HTMLSelectElement> & { etiqueta: string; ayuda?: string }) {
  return (
    <label className="block space-y-1.5 text-sm font-medium">
      <span className="text-zinc-700 dark:text-zinc-300">{etiqueta}</span>
      <select {...resto} className={CAMPO}>
        {children}
      </select>
      {ayuda && <span className="block text-xs font-normal text-zinc-500">{ayuda}</span>}
    </label>
  );
}

export function Texto({
  etiqueta,
  nombre,
  valor,
  placeholder,
  ayuda,
  requerido = false,
}: {
  etiqueta: string;
  nombre: string;
  valor?: string;
  placeholder?: string;
  ayuda?: string;
  requerido?: boolean;
}) {
  return (
    <label className="block space-y-1.5 text-sm font-medium">
      <span className="text-zinc-700 dark:text-zinc-300">{etiqueta}</span>
      <textarea
        name={nombre}
        defaultValue={valor}
        placeholder={placeholder}
        required={requerido}
        className={CAMPO + " min-h-24"}
      />
      {ayuda && <span className="block text-xs font-normal text-zinc-500">{ayuda}</span>}
    </label>
  );
}

export function Formulario({
  children,
  enviar,
  texto = "Guardar",
  reset = false,
  deshabilitado = false,
  motivoDeshabilitado,
}: {
  children: ReactNode;
  enviar: (data: FormData) => Promise<unknown>;
  texto?: string;
  reset?: boolean;
  deshabilitado?: boolean;
  motivoDeshabilitado?: string;
}) {
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState("");
  const [exito, setExito] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setOcupado(true);
    setError("");
    setExito(false);
    try {
      await enviar(new FormData(form));
      if (reset) form.reset();
      setExito(true);
    } catch (err) {
      setError(mensajeParaUsuario(err));
    } finally {
      setOcupado(false);
    }
  }
  return (
    <form className="space-y-4" onSubmit={submit}>
      <fieldset className="space-y-4" disabled={ocupado || deshabilitado}>
        {children}
        <div className="space-y-1.5">
          <Boton
            type="submit"
            className="w-full sm:w-auto"
            cargando={ocupado}
            disabled={ocupado || deshabilitado}
          >
            {ocupado ? "Procesando…" : texto}
          </Boton>
          {deshabilitado && motivoDeshabilitado && (
            <p className="text-xs text-amber-600 dark:text-amber-400">
              Falta: {motivoDeshabilitado}
            </p>
          )}
        </div>
      </fieldset>
      {error && <Aviso tono="error">{error}</Aviso>}
      {exito && !error && <Aviso tono="exito">Operación completada.</Aviso>}
    </form>
  );
}

export const valor = (data: FormData, nombre: string) => String(data.get(nombre) ?? "");
export const numero = (data: FormData, nombre: string) => Number(valor(data, nombre));
export const marcar = (data: FormData, nombre: string) => data.has(nombre);
