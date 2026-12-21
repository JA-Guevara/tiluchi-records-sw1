import { useState } from "react";
import { useNavigate } from "react-router";
import { Bell } from "lucide-react";
import { Aviso, Boton, ResultadoConsulta } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import {
  useAvisos,
  useAvisosEnVivo,
  useCantidadNoLeidos,
  useLeerAviso,
  useLeerTodos,
} from "../api/notificaciones";

export function BandejaAvisos() {
  const [abierta, setAbierta] = useState(false);
  const [error, setError] = useState("");
  const avisos = useAvisos();
  const cantidad = useCantidadNoLeidos().data?.cantidad ?? avisos.data?.length ?? 0;
  const leer = useLeerAviso();
  const leerTodos = useLeerTodos();
  const navegar = useNavigate();
  useAvisosEnVivo();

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
        </div>
      )}
    </div>
  );
}
