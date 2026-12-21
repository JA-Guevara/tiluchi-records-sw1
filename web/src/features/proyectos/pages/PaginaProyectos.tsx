import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { FolderPlus } from "lucide-react";
import { formatearFecha } from "@/shared/lib/formato";
import { mensajeParaUsuario } from "@/shared/api/errores";
import {
  Campo,
  Texto,
  Selector,
  Encabezado,
  ResultadoConsulta,
  Formulario,
  Boton,
  Panel,
  Aviso,
  DialogoConfirmacion,
  EstadoVacio,
  useToast,
  valor,
} from "@/shared/ui";
import { PortadaProyecto } from "../components/PortadaProyecto";
import {
  useProyectos,
  useCrearProyecto,
  useDuplicarProyecto,
  useEliminarProyecto,
  type OrdenProyectos,
} from "../api/proyectos";

export function PaginaProyectos() {
  const [busqueda, setBusqueda] = useState("");
  const [pagina, setPagina] = useState(1);
  const [orden, setOrden] = useState<OrdenProyectos | "">("");
  const [tipo, setTipo] = useState("");
  const [crear, setCrear] = useState(false);
  const [porEliminar, setPorEliminar] = useState<{ id: string; titulo: string } | null>(null);
  const q = useProyectos({ busqueda, pagina, ordenar_por: orden, tipo_resultado: tipo });
  const nuevo = useCrearProyecto();
  const duplicar = useDuplicarProyecto();
  const borrar = useEliminarProyecto();
  const toast = useToast();
  const navegar = useNavigate();

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Proyectos"
        descripcion="Organiza tus producciones musicales y audiovisuales."
        acciones={
          <Boton data-tour="crear-proyecto" onClick={() => setCrear(!crear)}>
            Nuevo proyecto
          </Boton>
        }
      />
      {crear && (
        <Panel>
          <Formulario
            texto="Crear proyecto"
            enviar={async (d) => {
              const p = await nuevo.mutateAsync({
                titulo: valor(d, "titulo"),
                descripcion: valor(d, "descripcion"),
              });
              toast.exito("Proyecto creado", p.titulo);
              navegar(`/proyectos/${p.id}/archivos`);
            }}
          >
            <Campo etiqueta="Título" name="titulo" required />
            <Texto etiqueta="Descripción" nombre="descripcion" />
          </Formulario>
        </Panel>
      )}
      <div data-tour="buscar-proyectos" className="grid gap-3 sm:grid-cols-3">
        <Campo
          etiqueta="Buscar proyectos"
          type="search"
          value={busqueda}
          onChange={(e) => {
            setBusqueda(e.target.value);
            setPagina(1);
          }}
        />
        <Selector
          etiqueta="Orden"
          value={orden}
          onChange={(e) => {
            setOrden(e.target.value as OrdenProyectos | "");
            setPagina(1);
          }}
        >
          <option value="">Recientes</option>
          <option value="nombre_asc">Título</option>
          <option value="creado_desc">Fecha de creación</option>
        </Selector>
        <Selector
          etiqueta="Tipo de resultado"
          value={tipo}
          onChange={(e) => {
            setTipo(e.target.value);
            setPagina(1);
          }}
        >
          <option value="">Todos</option>
          <option value="KARAOKE_VIDEO">Karaoke</option>
          <option value="FACE_SWAP_RESULT_VIDEO">Reemplazo facial</option>
          <option value="FINAL_VIDEOCLIP">Videoclip</option>
        </Selector>
      </div>
      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {!q.data?.items.length && (
          <EstadoVacio
            icono={<FolderPlus size={28} aria-hidden="true" />}
            titulo="Todavía no tienes proyectos"
            descripcion="Crea tu primer proyecto para subir una canción o un video y producir karaoke, videoclips o reemplazo facial."
            textoAccion="Crear primer proyecto"
            alAccionar={() => setCrear(true)}
          />
        )}
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {q.data?.items.map((p) => (
            <Panel key={p.id}>
              <PortadaProyecto titulo={p.titulo} id={p.portada_activo_id} />
              <Link className="block hover:text-brand-600" to={"/proyectos/" + p.id}>
                <h2 className="font-semibold text-lg">{p.titulo}</h2>
                <p className="text-sm text-zinc-500">{p.descripcion || "Sin descripción"}</p>
                <p className="text-xs text-zinc-500 mt-3">{formatearFecha(p.actualizado_en)}</p>
              </Link>
              <div className="flex gap-2 mt-4">
                <Boton
                  variante="secundario"
                  disabled={duplicar.isPending}
                  onClick={() =>
                    void duplicar
                      .mutateAsync({ id: p.id })
                      .then(() => toast.exito("Proyecto duplicado", p.titulo))
                      .catch((e) => toast.error("No se pudo duplicar", mensajeParaUsuario(e)))
                  }
                >
                  Duplicar
                </Boton>
                <Boton
                  variante="peligro"
                  disabled={borrar.isPending}
                  onClick={() => setPorEliminar({ id: p.id, titulo: p.titulo })}
                >
                  Eliminar
                </Boton>
              </div>
            </Panel>
          ))}
        </div>
        {(duplicar.error || borrar.error) && (
          <Aviso tono="error">No se pudo completar la acción.</Aviso>
        )}
        <div className="flex items-center gap-3">
          <Boton
            variante="secundario"
            disabled={pagina === 1}
            onClick={() => setPagina(pagina - 1)}
          >
            Anterior
          </Boton>
          <span>Página {pagina}</span>
          <Boton
            variante="secundario"
            disabled={!q.data || pagina * q.data.tamano >= q.data.total}
            onClick={() => setPagina(pagina + 1)}
          >
            Siguiente
          </Boton>
        </div>
      </ResultadoConsulta>
      <DialogoConfirmacion
        abierto={Boolean(porEliminar)}
        titulo="Eliminar proyecto"
        mensaje={`¿Seguro que quieres eliminar "${porEliminar?.titulo ?? ""}"?`}
        detalles={[
          "Se borrarán todos los archivos subidos y generados de este proyecto.",
          "Se eliminarán los procesos, consentimientos e historial asociados.",
          "Esta acción no se puede deshacer.",
        ]}
        textoConfirmar="Eliminar proyecto"
        ocupado={borrar.isPending}
        alCancelar={() => setPorEliminar(null)}
        alConfirmar={async () => {
          if (!porEliminar) return;
          try {
            await borrar.mutateAsync(porEliminar.id);
            toast.exito("Proyecto eliminado", porEliminar.titulo);
          } catch (e) {
            toast.error("No se pudo eliminar", mensajeParaUsuario(e));
          } finally {
            setPorEliminar(null);
          }
        }}
      />
    </section>
  );
}
