import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { Bell, BellRing } from "lucide-react";
import { Aviso, Boton, ResultadoConsulta, useToast } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import {
  useActivarPush,
  useAvisos,
  useAvisosEnVivo,
  useCantidadNoLeidos,
  useEstadoPush,
  useLeerAviso,
  useLeerTodos,
} from "../api/notificaciones";

export function BandejaAvisos() {
  const [abierta, setAbierta] = useState(false);
  const [error, setError] = useState("");
  const avisos = useAvisos();
  const cantidad = useCantidadNoLeidos().data?.cantidad ?? avisos.data?.length ?? 0;
  const estadoPush = useEstadoPush();
  const activarPush = useActivarPush();
  const leer = useLeerAviso();
  const leerTodos = useLeerTodos();
  const toast = useToast();
  const navegar = useNavigate();
  useAvisosEnVivo(avisos.data);

  return (
    <div className="relative">
      <Boton
        variante="secundario"
        aria-label={`Avisos: ${cantidad} sin leer`}
        className="relative flex items-center gap-2"
        onClick={() => setAbierta(!abierta)}
      >
        <Bell size={17} />
        <span className="hidden sm:inline">Avisos</span>
        {cantidad > 0 && (
          <span className="min-w-5 rounded-full bg-brand-500 px-1.5 text-xs font-bold text-zinc-950">
            {cantidad > 99 ? "99+" : cantidad}
          </span>
        )}
      </Boton>
      {abierta && (
        <div className="absolute z-30 top-full right-0 mt-2 w-80 rounded-lg border border-zinc-300 bg-white dark:border-zinc-700 dark:bg-zinc-900 p-3 shadow-lg space-y-3 max-h-[28rem] overflow-auto">
          <div className="flex items-center justify-between">
            <p className="font-semibold">Avisos</p>
            {cantidad > 0 && (
              <button
                className="text-xs text-brand-600 dark:text-brand-400 hover:underline"
                onClick={() =>
                  void leerTodos.mutateAsync().catch((e) => setError(mensajeParaUsuario(e)))
                }
              >
                Marcar todo como leído
              </button>
            )}
          </div>
          {estadoPush.data === "inactivo" && (
            <div className="rounded-lg border border-brand-200 bg-brand-50/70 dark:border-brand-900 dark:bg-brand-950/40 p-2.5 text-xs space-y-2">
              <p className="flex items-start gap-1.5 text-zinc-700 dark:text-zinc-300">
                <BellRing
                  size={14}
                  className="mt-0.5 shrink-0 text-brand-600 dark:text-brand-400"
                />
                <span>Recibe alertas en este navegador aunque cierres esta pestaña.</span>
              </p>
              <Boton
                type="button"
                disabled={activarPush.isPending}
                onClick={() => {
                  setError("");
                  void activarPush
                    .mutateAsync()
                    .then(() => toast.exito("Avisos activados en este navegador."))
                    .catch((e) => setError(mensajeParaUsuario(e)));
                }}
              >
                {activarPush.isPending ? "Activando..." : "Activar push en este navegador"}
              </Boton>
            </div>
          )}
          {estadoPush.data === "bloqueado" && (
            <p className="rounded-lg border border-amber-200 bg-amber-50/70 dark:border-amber-900/60 dark:bg-amber-950/30 p-2 text-xs text-zinc-700 dark:text-zinc-300">
              Notificaciones bloqueadas en este navegador. Habilítalas desde el candado de la URL.
            </p>
          )}
          <ResultadoConsulta pendiente={avisos.isPending} error={avisos.error}>
            {avisos.data?.map((n) => (
              <div
                key={n.id}
                className="border-b border-zinc-200 dark:border-zinc-700 pb-2 space-y-1 text-sm"
              >
                <p className="font-medium">{n.titulo}</p>
                <p className="text-zinc-600 dark:text-zinc-400">{n.cuerpo}</p>
                <p className="text-xs text-zinc-500">{new Date(n.creada_en).toLocaleString()}</p>
                <div className="flex flex-wrap gap-2 pt-1">
                  {n.enlace && (
                    <Boton
                      onClick={() => {
                        setError("");
                        void leer
                          .mutateAsync(n.id)
                          .then(() => {
                            setAbierta(false);
                            navegar(n.enlace!);
                          })
                          .catch((e) => setError(mensajeParaUsuario(e)));
                      }}
                    >
                      Abrir
                    </Boton>
                  )}
                  <Boton
                    variante="secundario"
                    onClick={() =>
                      void leer.mutateAsync(n.id).catch((e) => setError(mensajeParaUsuario(e)))
                    }
                  >
                    Marcar leído
                  </Boton>
                </div>
              </div>
            ))}
            {avisos.data?.length === 0 && <p className="text-sm">No hay avisos pendientes.</p>}
          </ResultadoConsulta>
          {error && <Aviso tono="error">{error}</Aviso>}
          <div className="border-t border-zinc-200 dark:border-zinc-800 pt-2 flex justify-end">
            <Link
              to="/perfil?tab=notificaciones"
              onClick={() => setAbierta(false)}
              className="text-xs font-medium text-brand-600 dark:text-brand-400 hover:underline"
            >
              Preferencias y dispositivos →
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
