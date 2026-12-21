import { useState } from "react";
import { useNavigate } from "react-router";
import {
  Campo,
  Formulario,
  Panel,
  Encabezado,
  ResultadoConsulta,
  Boton,
  DialogoConfirmacion,
  useToast,
  valor,
} from "@/shared/ui";
import { useActualizarPerfil, useEliminarCuenta, usePassword, usePerfil } from "../api/cuentas";
import { PanelNotificaciones, desactivarPush } from "@/features/notificaciones";
import { useSesion } from "../components/ProveedorSesion";
import { mensajeParaUsuario } from "@/shared/api/errores";

export function PaginaPerfil() {
  const q = usePerfil();
  const actualizar = useActualizarPerfil();
  const password = usePassword();
  const eliminar = useEliminarCuenta();
  const { salir, refrescar } = useSesion();
  const toast = useToast();
  const navegar = useNavigate();
  const [passwordEliminar, setPasswordEliminar] = useState("");
  const [confirmarEliminar, setConfirmarEliminar] = useState(false);

  return (
    <section className="space-y-5">
      <Encabezado titulo="Mi perfil" />
      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {q.data && (
          <div className="grid gap-5 lg:grid-cols-2">
            <Panel>
              <h2 className="text-lg font-semibold mb-4">Datos personales</h2>
              <p className="text-sm text-zinc-500 mb-4">
                {q.data.correo} · {q.data.rol}
              </p>
              <Formulario
                enviar={async (d) => {
                  await actualizar.mutateAsync({
                    nombre: valor(d, "nombre"),
                    telefono: valor(d, "telefono"),
                  });
                  await refrescar();
                  toast.exito("Perfil actualizado");
                }}
              >
                <Campo etiqueta="Nombre" name="nombre" defaultValue={q.data.nombre ?? ""} />
                <Campo etiqueta="Teléfono" name="telefono" defaultValue={q.data.telefono ?? ""} />
              </Formulario>
            </Panel>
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
            <PanelNotificaciones />
            <Panel>
              <h2 className="text-lg font-semibold mb-3">Sesiones</h2>
              <Boton
                variante="secundario"
                onClick={() => void desactivarPush().finally(() => salir(true))}
              >
                Cerrar en todos los dispositivos
              </Boton>
            </Panel>
            <Panel>
              <h2 className="text-lg font-semibold mb-3 text-red-600">Eliminar cuenta</h2>
              <p className="text-sm mb-3 text-zinc-500">
                Esta acción elimina permanentemente tus proyectos, archivos, consentimientos y
                datos. Ingresa tu contraseña actual para continuar.
              </p>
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
