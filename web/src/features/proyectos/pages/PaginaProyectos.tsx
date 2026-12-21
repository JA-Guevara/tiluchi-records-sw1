import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { FolderPlus, Plus } from "lucide-react";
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
  Dialogo,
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
  const [params, setParams] = useSearchParams();
  const [busqueda, setBusqueda] = useState("");
  const [pagina, setPagina] = useState(1);
  const [orden, setOrden] = useState<OrdenProyectos | "">("");
  const [tipo, setTipo] = useState("");
  const [crear, setCrear] = useState(() => params.get("nuevo") === "1");
  const [porEliminar, setPorEliminar] = useState<{ id: string; titulo: string } | null>(null);
  const q = useProyectos({ busqueda, pagina, ordenar_por: orden, tipo_resultado: tipo });
  const nuevo = useCrearProyecto();
  const duplicar = useDuplicarProyecto();
  const borrar = useEliminarProyecto();
  const toast = useToast();
  const navegar = useNavigate();

  const total = q.data?.total ?? 0;
  const tamano = q.data?.tamano ?? 20;
  const hayPaginacion = pagina > 1 || total > tamano;

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Proyectos"
        descripcion="Organiza tus canciones, karaokes, videoclips y reemplazos faciales en un solo lugar."
        acciones={
          <Boton data-tour="crear-proyecto" onClick={() => setCrear(true)}>
            <Plus size={16} aria-hidden="true" /> Nuevo proyecto
          </Boton>
        }
      />

      <Dialogo
        abierto={crear}
        titulo="Nuevo proyecto"
        descripcion="Dale un nombre claro a tu producción; luego pasarás directo a subir tus archivos."
        alCerrar={() => {
          setCrear(false);
          if (params.has("nuevo")) setParams({}, { replace: true });
        }}
      >
        <Formulario
          texto="Crear proyecto"
          enviar={async (d) => {
            const p = await nuevo.mutateAsync({
              titulo: valor(d, "titulo"),
              descripcion: valor(d, "descripcion"),
            });
            setCrear(false);
            toast.exito("Proyecto creado", p.titulo);
            navegar(`/proyectos/${p.id}/archivos`);
          }}
        >
          <Campo etiqueta="Título" name="titulo" placeholder="Ej.: Balada acústica 2026" required />
          <Texto
            etiqueta="Descripción"
            nombre="descripcion"
            placeholder="Opcional: notas sobre el estilo, letra o idea visual."
          />
        </Formulario>
      </Dialogo>

      {(total > 0 || busqueda || tipo || orden) && (
        <div
          data-tour="buscar-proyectos"
          className="grid gap-3 sm:grid-cols-[1fr_180px_190px] rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white/70 dark:bg-zinc-900/50 p-3.5"
        >
          <Campo
            etiqueta="Buscar proyectos"
            type="search"
            placeholder="Nombre o descripción…"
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
            <option value="nombre_asc">Título (A–Z)</option>
            <option value="creado_desc">Más nuevos</option>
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
      )}

      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {!q.data?.items.length && (
          <EstadoVacio
            icono={<FolderPlus size={28} aria-hidden="true" />}
            titulo={busqueda || tipo ? "Sin resultados" : "Todavía no tienes proyectos"}
            descripcion={
              busqueda || tipo
                ? "Prueba con otro término de búsqueda o quita los filtros."
                : "Crea tu primer proyecto para subir una canción o un vídeo y producir karaoke, videoclips o reemplazo facial."
            }
            textoAccion={busqueda || tipo ? undefined : "Crear primer proyecto"}
            alAccionar={busqueda || tipo ? undefined : () => setCrear(true)}
          />
        )}
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {q.data?.items.map((p) => (
            <Panel key={p.id} className="flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <PortadaProyecto titulo={p.titulo} id={p.portada_activo_id} />
                <Link className="block group" to={"/proyectos/" + p.id}>
                  <h2 className="font-semibold text-lg group-hover:text-brand-600 dark:group-hover:text-brand-400 transition">
                    {p.titulo}
                  </h2>
                  <p className="text-sm text-zinc-500 line-clamp-2">
                    {p.descripcion || "Sin descripción"}
                  </p>
                  <p className="text-xs text-zinc-400 mt-2">
                    Actualizado: {formatearFecha(p.actualizado_en)}
                  </p>
                </Link>
              </div>
              <div className="flex flex-wrap gap-2 pt-2 border-t border-zinc-200/70 dark:border-zinc-800">
                <Link
                  to={"/proyectos/" + p.id}
                  className="inline-flex items-center justify-center rounded-xl bg-brand-500 px-3.5 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-brand-400 transition"
                >
                  Abrir estudio
                </Link>
                <Boton
                  variante="secundario"
                  className="px-3 py-1.5 text-xs"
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
                  className="px-3 py-1.5 text-xs ml-auto"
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
        {hayPaginacion && (
          <div className="flex items-center gap-3 pt-2">
            <Boton
              variante="secundario"
              disabled={pagina === 1}
              onClick={() => setPagina(pagina - 1)}
            >
              Anterior
            </Boton>
            <span className="text-sm text-zinc-500">
              Página {pagina} · {total} proyectos
            </span>
            <Boton
              variante="secundario"
              disabled={pagina * tamano >= total}
              onClick={() => setPagina(pagina + 1)}
            >
              Siguiente
            </Boton>
          </div>
        )}
      </ResultadoConsulta>

      <DialogoConfirmacion
        abierto={Boolean(porEliminar)}
        titulo="Eliminar proyecto"
        mensaje={`¿Seguro que quieres eliminar "${porEliminar?.titulo ?? ""}"?`}
        detalles={[
          "Se borrarán todos los archivos subidos y generados de este proyecto.",
          "Se cancelarán y eliminarán sus procesos e historial.",
        ]}
        textoConfirmar="Sí, eliminar proyecto"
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
