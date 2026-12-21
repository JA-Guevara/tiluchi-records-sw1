import { useState } from "react";
import { Aviso, Boton, Panel, ResultadoConsulta } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import { textoEstadoPush } from "../model/push";
import {
  useActivarPush,
  useDesactivarPush,
  useDispositivos,
  useEnviarPrueba,
  useEstadoPush,
  useGuardarPreferencias,
  usePreferencias,
  useQuitarDispositivo,
} from "../api/notificaciones";

/** Activar los avisos en este navegador, elegir qué llega por push y ver mis dispositivos. */
export function PanelNotificaciones() {
  const estado = useEstadoPush();
  const activar = useActivarPush();
  const desactivar = useDesactivarPush();
  const prueba = useEnviarPrueba();
  const preferencias = usePreferencias();
  const guardar = useGuardarPreferencias();
  const dispositivos = useDispositivos();
  const quitar = useQuitarDispositivo();
  const [mensaje, setMensaje] = useState<{ tono: "exito" | "error"; texto: string } | null>(null);

  const ejecutar = <T,>(accion: () => Promise<T>, exito: string | ((res: T) => string)) => {
    setMensaje(null);
    void accion()
      .then((res) =>
        setMensaje({ tono: "exito", texto: typeof exito === "function" ? exito(res) : exito }),
      )
      .catch((e) => setMensaje({ tono: "error", texto: mensajeParaUsuario(e) }));
  };

  const puedeProbar = estado.data === "activo" || (dispositivos.data?.length ?? 0) > 0;

  const pref = preferencias.data;
  const cambiarPreferencia = (push_habilitado: boolean, silenciados: string[]) =>
    ejecutar(
      () => guardar.mutateAsync({ push_habilitado, tipos_silenciados: silenciados }),
      "Preferencias guardadas.",
    );

  return (
    <Panel>
      <h2 className="text-lg font-semibold mb-2">Notificaciones</h2>
      <ResultadoConsulta pendiente={estado.isPending} error={estado.error}>
        {estado.data && (
          <div className="space-y-3">
            <p className="text-sm text-zinc-600 dark:text-zinc-400" data-estado-push={estado.data}>
              {textoEstadoPush(estado.data)}
            </p>
            <div className="flex flex-wrap gap-2">
              {estado.data === "inactivo" && (
                <Boton
                  disabled={activar.isPending}
                  onClick={() =>
                    ejecutar(() => activar.mutateAsync(), "Avisos activados en este navegador.")
                  }
                >
                  Activar en este navegador
                </Boton>
              )}
              {puedeProbar && (
                <Boton
                  disabled={prueba.isPending}
                  onClick={() =>
                    ejecutar(
                      () => prueba.mutateAsync(),
                      (res) =>
                        res.dispositivos > 0
                          ? `Aviso de prueba enviado a ${res.dispositivos} dispositivo(s).`
                          : "Aviso de prueba guardado en tu bandeja.",
                    )
                  }
                >
                  Enviar aviso de prueba
                </Boton>
              )}
              {estado.data === "activo" && (
                <Boton
                  variante="secundario"
                  disabled={desactivar.isPending}
                  onClick={() =>
                    ejecutar(() => desactivar.mutateAsync(), "Avisos desactivados aquí.")
                  }
                >
                  Desactivar aquí
                </Boton>
              )}
            </div>
          </div>
        )}
      </ResultadoConsulta>

      {pref && (
        <fieldset className="mt-4 space-y-2 text-sm">
          <legend className="font-medium mb-1">Qué avisos llegan al navegador y al celular</legend>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={pref.push_habilitado}
              onChange={(e) => cambiarPreferencia(e.target.checked, pref.tipos_silenciados)}
            />
            Recibir notificaciones push
          </label>
          {pref.tipos_disponibles.map((t) => (
            <label key={t.tipo} className="flex items-center gap-2 pl-5">
              <input
                type="checkbox"
                disabled={!pref.push_habilitado}
                checked={!pref.tipos_silenciados.includes(t.tipo)}
                onChange={(e) =>
                  cambiarPreferencia(
                    pref.push_habilitado,
                    e.target.checked
                      ? pref.tipos_silenciados.filter((x) => x !== t.tipo)
                      : [...pref.tipos_silenciados, t.tipo],
                  )
                }
              />
              {t.nombre}
            </label>
          ))}
          <p className="text-xs text-zinc-500">Los avisos siempre quedan en la campana.</p>
        </fieldset>
      )}

      {dispositivos.data && dispositivos.data.length > 0 && (
        <div className="mt-4 text-sm">
          <p className="font-medium mb-1">Dispositivos que reciben avisos</p>
          <ul className="space-y-1">
            {dispositivos.data.map((d) => (
              <li key={d.id} className="flex items-center justify-between gap-2">
                <span>
                  {d.nombre ?? (d.canal === "FCM" ? "Celular Android" : "Navegador")}
                  <span className="text-xs text-zinc-500">
                    {" "}
                    · {d.canal === "FCM" ? "app" : "web"}
                  </span>
                </span>
                <button
                  className="text-xs text-red-600 hover:underline"
                  onClick={() => ejecutar(() => quitar.mutateAsync(d.id), "Dispositivo quitado.")}
                >
                  Quitar
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {mensaje && (
        <div className="mt-3">
          <Aviso tono={mensaje.tono}>{mensaje.texto}</Aviso>
        </div>
      )}
    </Panel>
  );
}
