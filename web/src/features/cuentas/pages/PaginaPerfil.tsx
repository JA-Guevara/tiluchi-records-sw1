import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { Bell, Lock, User } from "lucide-react";
import {
  Campo,
  Formulario,
  Panel,
  Encabezado,
  ResultadoConsulta,
  Boton,
  DialogoConfirmacion,
  Insignia,
  useToast,
  valor,
} from "@/shared/ui";
import { useActualizarPerfil, useEliminarCuenta, usePassword, usePerfil } from "../api/cuentas";
import { PanelNotificaciones, desactivarPush } from "@/features/notificaciones";
import { useSesion } from "../components/ProveedorSesion";
import { mensajeParaUsuario } from "@/shared/api/errores";

type PestanaPerfil = "cuenta" | "notificaciones" | "seguridad";

export function PaginaPerfil() {
  const q = usePerfil();
  const actualizar = useActualizarPerfil();
  const password = usePassword();
  const eliminar = useEliminarCuenta();
  const { salir, refrescar } = useSesion();
  const toast = useToast();
  const navegar = useNavigate();
  const [parametros, setParametros] = useSearchParams();
  const tabUrl = parametros.get("tab");
  const pestana: PestanaPerfil =
    tabUrl === "notificaciones" || tabUrl === "seguridad" ? tabUrl : "cuenta";
  const elegirPestana = (clave: PestanaPerfil) =>
    setParametros(clave === "cuenta" ? {} : { tab: clave }, { replace: true });
  const [passwordEliminar, setPasswordEliminar] = useState("");
  const [confirmarEliminar, setConfirmarEliminar] = useState(false);

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Mi perfil"
        descripcion="Administra tus datos personales, avisos push y la seguridad de tu cuenta."
      />

      <div
        role="tablist"
        aria-label="Secciones de perfil"
        className="flex flex-wrap gap-2 border-b border-zinc-200 dark:border-zinc-800 pb-3"
      >
        {(
          [
            ["cuenta", "Mi cuenta", User],
            ["notificaciones", "Notificaciones", Bell],
            ["seguridad", "Seguridad", Lock],
          ] as const
        ).map(([clave, etiqueta, Icono]) => {
          const activa = pestana === clave;
          return (
            <button
              key={clave}
              type="button"
              role="tab"
              aria-selected={activa}
              onClick={() => elegirPestana(clave)}
              className={
                "inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition " +
                (activa
                  ? "bg-brand-500 text-zinc-950 shadow-sm"
                  : "bg-zinc-100 dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-200 dark:hover:bg-zinc-800")
              }
            >
              <Icono size={15} aria-hidden="true" />
              {etiqueta}
            </button>
          );
        })}
      </div>

      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {q.data && (
          <div className="max-w-3xl space-y-5 animate-aparecer">
            {pestana === "cuenta" && (
              <Panel className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-semibold">Datos personales</h2>
                    <p className="text-sm text-zinc-500">{q.data.correo}</p>
                  </div>
                  <Insignia tono="marca">
                    {q.data.rol === "ADMIN" ? "Administrador" : "Artista"}
                  </Insignia>
                </div>
                <Formulario
                  texto="Guardar cambios"
                  enviar={async (d) => {
                    await actualizar.mutateAsync({
                      nombre: valor(d, "nombre"),
                      telefono: valor(d, "telefono"),
                    });
                    await refrescar();
                    toast.exito("Perfil actualizado");
                  }}
                >
                  <Campo
                    etiqueta="Nombre"
                    name="nombre"
                    placeholder="Tu nombre visible"
                    defaultValue={q.data.nombre ?? ""}
                  />
                  <Campo
                    etiqueta="Teléfono"
                    name="telefono"
                    placeholder="Opcional"
                    defaultValue={q.data.telefono ?? ""}
                  />
                </Formulario>
              </Panel>
            )}

            {pestana === "notificaciones" && <PanelNotificaciones />}

            {pestana === "seguridad" && (
              <div className="space-y-5">
                <Panel>
                  <h2 className="text-lg font-semibold mb-4">Cambiar contraseña</h2>
                  <Formulario
                    reset
                    texto="Cambiar contraseña"
                    enviar={async (d) => {
                      await password.mutateAsync({
                        contrasena_actual: valor(d, "actual"),
                        nueva_contrasena: valor(d, "nueva"),
                      });
                      toast.exito("Contraseña actualizada");
                    }}
                  >
                    <Campo etiqueta="Contraseña actual" name="actual" type="password" required />
                    <Campo
                      etiqueta="Nueva contraseña"
                      name="nueva"
                      type="password"
                      minLength={8}
                      ayuda="Mínimo 8 caracteres combinando letras y números."
                      required
                    />
                  </Formulario>
                </Panel>

                <Panel className="space-y-3">
                  <div>
                    <h2 className="text-lg font-semibold">Sesiones activas</h2>
                    <p className="text-xs text-zinc-500">
                      Cierra tu sesión en todos los navegadores y teléfonos conectados.
                    </p>
                  </div>
                  <Boton
                    variante="secundario"
                    onClick={() => void desactivarPush().finally(() => salir(true))}
                  >
                    Cerrar en todos los dispositivos
                  </Boton>
                </Panel>

                <Panel className="border-red-500/35 space-y-3">
                  <div>
                    <h2 className="text-lg font-semibold text-red-600 dark:text-red-400">
                      Zona de peligro · Eliminar cuenta
                    </h2>
                    <p className="text-sm text-zinc-500">
                      Esta acción borra permanentemente tus proyectos, archivos, consentimientos y
                      datos de rostros. Ingresa tu contraseña actual para continuar.
                    </p>
                  </div>
                  <form
                    className="space-y-4"
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (!passwordEliminar.trim()) return;
                      setConfirmarEliminar(true);
                    }}
                  >
                    <Campo
                      etiqueta="Contraseña actual"
                      name="actual"
                      type="password"
                      value={passwordEliminar}
                      onChange={(e) => setPasswordEliminar(e.target.value)}
                      required
                    />
                    <Boton type="submit" variante="peligro" disabled={!passwordEliminar.trim()}>
                      Eliminar definitivamente
                    </Boton>
                  </form>
                </Panel>
              </div>
            )}
          </div>
        )}
      </ResultadoConsulta>

      <DialogoConfirmacion
        abierto={confirmarEliminar}
        titulo="Eliminar tu cuenta definitivamente"
        mensaje="Esta acción borrará toda tu información de TiluchiRecords y no se puede deshacer."
        detalles={[
          "Se eliminarán todos tus proyectos y biblioteca de archivos.",
          "Se purgarán tus procesos, consentimientos faciales y datos de rostros.",
          "Se cerrarán todas tus sesiones y suscripciones push.",
        ]}
        palabraConfirmacion="ELIMINAR"
        textoConfirmar="Sí, eliminar mi cuenta"
        ocupado={eliminar.isPending}
        alCancelar={() => setConfirmarEliminar(false)}
        alConfirmar={async () => {
          try {
            await desactivarPush();
            await eliminar.mutateAsync(passwordEliminar);
            setConfirmarEliminar(false);
            navegar("/iniciar-sesion");
          } catch (e) {
            toast.error("No se pudo eliminar la cuenta", mensajeParaUsuario(e));
            setConfirmarEliminar(false);
          }
        }}
      />
    </section>
  );
}
