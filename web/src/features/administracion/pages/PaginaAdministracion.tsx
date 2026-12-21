import { useState } from "react";
import { useSesion } from "@/features/cuentas";
import {
  Encabezado,
  Panel,
  Campo,
  Selector,
  Formulario,
  Boton,
  Aviso,
  ResultadoConsulta,
  DialogoConfirmacion,
  Insignia,
  useToast,
  numero,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import {
  useUsuarios,
  useEstadoUsuario,
  useLimites,
  useActualizarLimites,
  useSistema,
  useProcesosAdmin,
  useAuditoria,
  useLimpiar,
} from "../api/admin";
function Limites({ id }: { id: string }) {
  const q = useLimites(id);
  const guardar = useActualizarLimites(id);
  return (
    <ResultadoConsulta pendiente={q.isPending} error={q.error}>
      {q.data && (
        <Formulario
          texto="Actualizar límites"
          enviar={(d) =>
            guardar.mutateAsync({
              max_tamano_mb: numero(d, "mb"),
              max_duracion_segundos: numero(d, "s"),
              max_procesos_simultaneos: numero(d, "p"),
            })
          }
        >
          <Campo
            etiqueta="Tamaño máximo (MB)"
            name="mb"
            type="number"
            min="1"
            defaultValue={q.data.max_tamano_mb}
          />
          <Campo
            etiqueta="Duración máxima (s)"
            name="s"
            type="number"
            min="1"
            defaultValue={q.data.max_duracion_segundos}
          />
          <Campo
            etiqueta="Procesos simultáneos"
            name="p"
            type="number"
            min="1"
            defaultValue={q.data.max_procesos_simultaneos}
          />
        </Formulario>
      )}
    </ResultadoConsulta>
  );
}
function Paginacion({
  pagina,
  total,
  cambiar,
}: {
  pagina: number;
  total: number;
  cambiar: (n: number) => void;
}) {
  return (
    <div className="flex items-center gap-3 py-3">
      <Boton variante="secundario" disabled={pagina === 1} onClick={() => cambiar(pagina - 1)}>
        Anterior
      </Boton>
      <span>Página {pagina}</span>
      <Boton
        variante="secundario"
        disabled={pagina * 20 >= total}
        onClick={() => cambiar(pagina + 1)}
      >
        Siguiente
      </Boton>
    </div>
  );
}
function Admin() {
  const [q, setQ] = useState("");
  const [pag, setPag] = useState(1);
  const [procPag, setProcPag] = useState(1);
  const [auditPag, setAuditPag] = useState(1);
  const [estado, setEstado] = useState("");
  const [usuario, setUsuario] = useState("");
  const [error, setError] = useState("");
  const [usuarioACambiar, setUsuarioACambiar] = useState<{
    id: string;
    correo: string;
    activo: boolean;
  } | null>(null);
  const [minutosLimpiar, setMinutosLimpiar] = useState<number | null>(null);
  const toast = useToast();
  const usuarios = useUsuarios(q, pag);
  const cambiar = useEstadoUsuario();
  const sistema = useSistema();
  const procesos = useProcesosAdmin(estado, procPag);
  const auditoria = useAuditoria(auditPag);
  const limpiar = useLimpiar();
  return (
    <section className="space-y-5">
      <Encabezado titulo="Administración" />
      {error && <Aviso tono="error">{error}</Aviso>}
      <Panel>
        <h2 className="font-semibold mb-3">Usuarios y permisos</h2>
        <Campo
          etiqueta="Buscar usuario"
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPag(1);
          }}
        />
        <ResultadoConsulta pendiente={usuarios.isPending} error={usuarios.error}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left my-3">
              <thead>
                <tr>
                  <th>Usuario</th>
                  <th>Rol</th>
                  <th>Estado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {usuarios.data?.items.map((u) => (
                  <tr className="border-t" key={u.id}>
                    <td className="py-3">
                      {u.nombre ?? u.correo}
                      <br />
                      <small>{u.correo}</small>
                    </td>
                    <td>{u.rol}</td>
                    <td>
                      <Insignia tono={u.activo ? "exito" : "error"}>
                        {u.activo ? "Activo" : "Bloqueado"}
                      </Insignia>
                    </td>
                    <td className="flex flex-wrap gap-2 py-2">
                      <Boton variante="secundario" onClick={() => setUsuario(u.id)}>
                        Límites
                      </Boton>
                      <Boton
                        variante={u.activo ? "peligro" : "secundario"}
                        onClick={() =>
                          setUsuarioACambiar({ id: u.id, correo: u.correo, activo: u.activo })
                        }
                      >
                        {u.activo ? "Bloquear" : "Desbloquear"}
                      </Boton>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Paginacion pagina={pag} total={usuarios.data?.total ?? 0} cambiar={setPag} />
        </ResultadoConsulta>
        {usuario && (
          <div className="border-t pt-3">
            <Limites key={usuario} id={usuario} />
            <Boton variante="secundario" onClick={() => setUsuario("")}>
              Cerrar límites
            </Boton>
          </div>
        )}
      </Panel>
      <Panel>
        <h2 className="font-semibold mb-3">Estado del sistema e IA</h2>
        <ResultadoConsulta pendiente={sistema.isPending} error={sistema.error}>
          {sistema.data && (
            <div className="grid sm:grid-cols-2 gap-2">
              {Object.entries(sistema.data).map(([k, v]) => (
                <details key={k} className="border rounded-lg p-3">
                  <summary className="cursor-pointer font-medium">{k.replaceAll("_", " ")}</summary>
                  <pre className="whitespace-pre-wrap break-all text-xs">
                    {JSON.stringify(v, null, 2)}
                  </pre>
                </details>
              ))}
            </div>
          )}
        </ResultadoConsulta>
      </Panel>
      <Panel>
        <h2 className="font-semibold mb-3">Procesos del sistema</h2>
        <Selector
          etiqueta="Estado"
          value={estado}
          onChange={(e) => {
            setEstado(e.target.value);
            setProcPag(1);
          }}
        >
          <option value="">Todos</option>
          {["PENDING", "PROCESSING", "WAITING_USER", "COMPLETED", "FAILED", "CANCELLED"].map(
            (s) => (
              <option key={s}>{s}</option>
            ),
          )}
        </Selector>
        <ResultadoConsulta pendiente={procesos.isPending} error={procesos.error}>
          {procesos.data?.items.map((p) => (
            <div key={p.id} className="border-b py-3 text-sm">
              <strong>{p.tipo}</strong> · {p.estado} · {p.progreso}%
              <p>
                {p.etapa_actual ?? ""} {p.mensaje_error ?? ""}
              </p>
            </div>
          ))}
          <Paginacion pagina={procPag} total={procesos.data?.total ?? 0} cambiar={setProcPag} />
        </ResultadoConsulta>
      </Panel>
      <Panel>
        <h2 className="font-semibold mb-3">Auditoría</h2>
        <ResultadoConsulta pendiente={auditoria.isPending} error={auditoria.error}>
          {auditoria.data?.items.map((a) => (
            <details key={a.id} className="border-b py-2 text-sm">
              <summary>
                {a.evento} · {a.creado_en}
              </summary>
              <pre className="whitespace-pre-wrap break-all">{JSON.stringify(a, null, 2)}</pre>
            </details>
          ))}
          <Paginacion pagina={auditPag} total={auditoria.data?.total ?? 0} cambiar={setAuditPag} />
        </ResultadoConsulta>
      </Panel>
      <Panel>
        <h2 className="font-semibold mb-3">Mantenimiento de archivos</h2>
        <Formulario
          texto="Limpiar subidas huérfanas"
          enviar={async (d) => {
            setMinutosLimpiar(numero(d, "minutos"));
          }}
        >
          <Campo
            etiqueta="Antigüedad (minutos)"
            name="minutos"
            type="number"
            min="1"
            defaultValue="60"
          />
        </Formulario>
        {limpiar.data && (
          <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">{limpiar.data.mensaje}</p>
        )}
      </Panel>
      <DialogoConfirmacion
        abierto={Boolean(usuarioACambiar)}
        titulo={usuarioACambiar?.activo ? "Bloquear usuario" : "Desbloquear usuario"}
        mensaje={
          usuarioACambiar?.activo
            ? `¿Seguro que quieres bloquear la cuenta ${usuarioACambiar.correo}? Se revocarán sus sesiones activas.`
            : `¿Quieres desbloquear la cuenta ${usuarioACambiar?.correo ?? ""}?`
        }
        peligroso={Boolean(usuarioACambiar?.activo)}
        textoConfirmar={usuarioACambiar?.activo ? "Bloquear cuenta" : "Desbloquear cuenta"}
        ocupado={cambiar.isPending}
        alCancelar={() => setUsuarioACambiar(null)}
        alConfirmar={async () => {
          if (!usuarioACambiar) return;
          try {
            await cambiar.mutateAsync({
              usuario_id: usuarioACambiar.id,
              activo: !usuarioACambiar.activo,
            });
            toast.exito(
              usuarioACambiar.activo ? "Usuario bloqueado" : "Usuario desbloqueado",
              usuarioACambiar.correo,
            );
          } catch (e) {
            setError(mensajeParaUsuario(e));
          } finally {
            setUsuarioACambiar(null);
          }
        }}
      />
      <DialogoConfirmacion
        abierto={minutosLimpiar !== null}
        titulo="Limpiar subidas inconclusas"
        mensaje={`Se eliminarán las subidas sin confirmar con más de ${minutosLimpiar ?? 60} minutos de antigüedad.`}
        textoConfirmar="Ejecutar limpieza"
        ocupado={limpiar.isPending}
        alCancelar={() => setMinutosLimpiar(null)}
        alConfirmar={async () => {
          if (minutosLimpiar === null) return;
          try {
            const res = await limpiar.mutateAsync(minutosLimpiar);
            toast.exito("Limpieza completada", res.mensaje);
          } catch (e) {
            setError(mensajeParaUsuario(e));
          } finally {
            setMinutosLimpiar(null);
          }
        }}
      />
    </section>
  );
}
export function PaginaAdministracion() {
  const { usuario } = useSesion();
  return usuario?.rol === "ADMIN" ? (
    <Admin />
  ) : (
    <Aviso tono="error">No tienes permiso para acceder a administración.</Aviso>
  );
}
