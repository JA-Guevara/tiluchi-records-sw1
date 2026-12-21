import { useState } from "react";
import { useParams } from "react-router";
import {
  Disc3,
  FileText,
  Film,
  FolderOpen,
  Image as ImageIcon,
  Layers,
  LayoutGrid,
  List,
  Music,
  Music2,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useArchivos, useCargarMuestra, useEliminarActivo } from "../api/archivos";
import { PanelSubidaArchivos } from "../components/PanelSubidaArchivos";
import { RecortadorOnda } from "../components/RecortadorOnda";
import { VistaActivo } from "../components/VistaActivo";
import {
  agruparEnAlbumes,
  categoriaActivo,
  esIntermedioIA,
  etiquetaEstadoActivo,
  etiquetaTipoActivo,
  formatearDuracion,
  formatearTamano,
  type AlbumProduccion,
} from "../model/etiquetas";
import {
  Panel,
  Encabezado,
  ResultadoConsulta,
  Campo,
  Selector,
  Boton,
  Aviso,
  DialogoConfirmacion,
  EstadoVacio,
  Insignia,
  useToast,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import type { Dto } from "@/shared/api/tipos";

type FiltroCategoria = "todos" | "subidos" | "resultados" | "audio" | "video" | "imagen";
type ModoVistaBiblioteca = "album" | "lista";

function IconoCategoria({ mime }: { mime: string }) {
  const cat = categoriaActivo(mime);
  if (cat === "audio") {
    return (
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-500/15 text-brand-600 dark:text-brand-400">
        <Music size={17} aria-hidden="true" />
      </span>
    );
  }
  if (cat === "video") {
    return (
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-500/15 text-sky-600 dark:text-sky-400">
        <Film size={17} aria-hidden="true" />
      </span>
    );
  }
  if (cat === "imagen") {
    return (
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-amber-500/15 text-amber-600 dark:text-amber-400">
        <ImageIcon size={17} aria-hidden="true" />
      </span>
    );
  }
  return (
    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-200/80 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-300">
      <FileText size={17} aria-hidden="true" />
    </span>
  );
}

function TarjetaArchivo({
  activo,
  proyectoId,
  alPedirEliminar,
  compacto = false,
}: {
  activo: Dto<"ActivoItemSalida">;
  proyectoId: string;
  alPedirEliminar: (item: { id: string; nombre: string }) => void;
  compacto?: boolean;
}) {
  const est = etiquetaEstadoActivo(activo.estado);
  const dur = formatearDuracion(activo.duracion_segundos);
  const contenido = (
    <div className="space-y-3">
      <div className="flex justify-between items-start gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <IconoCategoria mime={activo.tipo_mime} />
          <div className="min-w-0 space-y-1">
            {compacto ? (
              <p className="font-medium break-all leading-snug text-sm">{activo.nombre_archivo}</p>
            ) : (
              <h2 className="font-semibold break-all leading-snug text-sm sm:text-base">
                {activo.nombre_archivo}
              </h2>
            )}
            <div className="flex flex-wrap items-center gap-1.5">
              <Insignia tono={activo.origen === "GENERATED" ? "marca" : "neutro"}>
                {etiquetaTipoActivo(activo.tipo)}
              </Insignia>
              <Insignia tono={est.tono}>{est.texto}</Insignia>
              <span className="text-xs text-zinc-500">
                {formatearTamano(activo.tamano_bytes)}
                {dur ? ` · ${dur}` : ""}
              </span>
            </div>
          </div>
        </div>
        <Boton
          variante="secundario"
          className="px-2.5 py-1.5 text-xs shrink-0"
          onClick={() => alPedirEliminar({ id: activo.id, nombre: activo.nombre_archivo })}
        >
          <Trash2 size={14} aria-hidden="true" /> Eliminar
        </Boton>
      </div>

      {activo.estado === "READY" && (
        <VistaActivo id={activo.id} mime={activo.tipo_mime} nombre={activo.nombre_archivo} />
      )}

      {activo.duracion_segundos && activo.estado === "READY" && (
        <RecortadorOnda
          proyectoId={proyectoId}
          activoId={activo.id}
          mime={activo.tipo_mime}
          duracionTotal={activo.duracion_segundos}
        />
      )}
    </div>
  );

  if (compacto) {
    return (
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-3">
        {contenido}
      </div>
    );
  }
  return <Panel>{contenido}</Panel>;
}

/**
 * Tarjeta tipo Álbum: muestra la entrega final protagonista arriba y agrupa
 * dentro de un desplegable las pistas/versiones de seguimiento de esa misma canción.
 */
function TarjetaAlbum({
  album,
  proyectoId,
  alPedirEliminar,
}: {
  album: AlbumProduccion<Dto<"ActivoItemSalida">>;
  proyectoId: string;
  alPedirEliminar: (item: { id: string; nombre: string }) => void;
}) {
  const { principal, seguimiento, titulo } = album;
  if (seguimiento.length === 0) {
    return (
      <TarjetaArchivo
        activo={principal}
        proyectoId={proyectoId}
        alPedirEliminar={alPedirEliminar}
      />
    );
  }

  const est = etiquetaEstadoActivo(principal.estado);
  const dur = formatearDuracion(principal.duracion_segundos);
  const resumenTipos = Array.from(new Set(seguimiento.map((x) => etiquetaTipoActivo(x.tipo)))).join(
    " · ",
  );

  return (
    <Panel className="space-y-3 border-brand-500/30">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-zinc-200/80 dark:border-zinc-800">
        <div className="flex items-center gap-2 min-w-0">
          <Disc3 size={16} className="text-brand-500 shrink-0" aria-hidden="true" />
          <span className="text-xs font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
            Álbum · {seguimiento.length + 1} archivos
          </span>
          <span className="text-xs text-zinc-500 truncate">— {titulo}</span>
        </div>
        <Insignia tono="exito">Entrega principal</Insignia>
      </div>

      <div className="flex justify-between items-start gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <IconoCategoria mime={principal.tipo_mime} />
          <div className="min-w-0 space-y-1">
            <h2 className="font-semibold break-all leading-snug text-sm sm:text-base">
              {principal.nombre_archivo}
            </h2>
            <div className="flex flex-wrap items-center gap-1.5">
              <Insignia tono={principal.origen === "GENERATED" ? "marca" : "neutro"}>
                {etiquetaTipoActivo(principal.tipo)}
              </Insignia>
              <Insignia tono={est.tono}>{est.texto}</Insignia>
              <span className="text-xs text-zinc-500">
                {formatearTamano(principal.tamano_bytes)}
                {dur ? ` · ${dur}` : ""}
              </span>
            </div>
          </div>
        </div>
        <Boton
          variante="secundario"
          className="px-2.5 py-1.5 text-xs shrink-0"
          onClick={() => alPedirEliminar({ id: principal.id, nombre: principal.nombre_archivo })}
        >
          <Trash2 size={14} aria-hidden="true" /> Eliminar
        </Boton>
      </div>

      {principal.estado === "READY" && (
        <VistaActivo
          id={principal.id}
          mime={principal.tipo_mime}
          nombre={principal.nombre_archivo}
        />
      )}

      {principal.duracion_segundos && principal.estado === "READY" && (
        <RecortadorOnda
          proyectoId={proyectoId}
          activoId={principal.id}
          mime={principal.tipo_mime}
          duracionTotal={principal.duracion_segundos}
        />
      )}

      <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-950/50 p-3 space-y-2.5">
        <summary className="cursor-pointer text-xs font-medium text-zinc-700 dark:text-zinc-300 flex flex-wrap items-center justify-between gap-2 select-none">
          <span className="flex items-center gap-1.5">
            <Layers size={14} className="text-brand-500" aria-hidden="true" />
            <span>Pistas y seguimiento de esta canción ({seguimiento.length})</span>
          </span>
          <span className="text-[11px] text-zinc-500">{resumenTipos}</span>
        </summary>
        <div className="space-y-2.5 pt-2">
          {seguimiento.map((item) => (
            <TarjetaArchivo
              key={item.id}
              activo={item}
              proyectoId={proyectoId}
              alPedirEliminar={alPedirEliminar}
              compacto
            />
          ))}
        </div>
      </details>
    </Panel>
  );
}

export function PaginaArchivos() {
  const id = useParams().proyectoId ?? "";
  const q = useArchivos(id);
  const muestra = useCargarMuestra(id);
  const eliminar = useEliminarActivo(id);
  const toast = useToast();

  const [vista, setVista] = useState<ModoVistaBiblioteca>("album");
  const [categoria, setCategoria] = useState<FiltroCategoria>("todos");
  const [filtro, setFiltro] = useState("");
  const [origen, setOrigen] = useState("");
  const [error, setError] = useState("");
  const [porEliminar, setPorEliminar] = useState<{ id: string; nombre: string } | null>(null);
  const [confirmarLimpiarIntermedios, setConfirmarLimpiarIntermedios] = useState(false);
  const [limpiandoIntermedios, setLimpiandoIntermedios] = useState(false);

  async function cargarCancionMuestra() {
    setError("");
    try {
      const res = await muestra.mutateAsync();
      toast.exito("Pista de muestra lista", `${res.nombre_archivo} (12 s) añadida al proyecto.`);
    } catch (err) {
      const msg = mensajeParaUsuario(err);
      setError(msg);
      toast.error("No se pudo cargar la muestra", msg);
    }
  }

  const todos = q.data ?? [];
  const todosPrincipales = todos.filter((a) => !esIntermedioIA(a.tipo, a.origen));
  const todosIntermedios = todos.filter((a) => esIntermedioIA(a.tipo, a.origen));

  const filtrados = todos.filter((a) => {
    if (!a.nombre_archivo.toLowerCase().includes(filtro.toLowerCase())) return false;
    if (origen && a.origen !== origen) return false;
    if (categoria === "subidos") return a.origen === "UPLOADED";
    if (categoria === "resultados") {
      return a.origen === "GENERATED" && !esIntermedioIA(a.tipo, a.origen);
    }
    if (categoria === "audio") return categoriaActivo(a.tipo_mime) === "audio";
    if (categoria === "video") return categoriaActivo(a.tipo_mime) === "video";
    if (categoria === "imagen") return categoriaActivo(a.tipo_mime) === "imagen";
    return true;
  });

  const mostrarTodoDirecto = Boolean(filtro.trim());
  const principales = mostrarTodoDirecto
    ? filtrados
    : filtrados.filter((a) => !esIntermedioIA(a.tipo, a.origen));
  const intermedios = mostrarTodoDirecto
    ? []
    : filtrados.filter((a) => esIntermedioIA(a.tipo, a.origen));

  const albumes = agruparEnAlbumes(principales);

  const conteos = {
    todos: todosPrincipales.length,
    subidos: todosPrincipales.filter((a) => a.origen === "UPLOADED").length,
    resultados: todosPrincipales.filter((a) => a.origen === "GENERATED").length,
    audio: todosPrincipales.filter((a) => categoriaActivo(a.tipo_mime) === "audio").length,
    video: todosPrincipales.filter((a) => categoriaActivo(a.tipo_mime) === "video").length,
    imagen: todosPrincipales.filter((a) => categoriaActivo(a.tipo_mime) === "imagen").length,
  };

  async function limpiarTodosIntermedios() {
    setLimpiandoIntermedios(true);
    setError("");
    let eliminados = 0;
    try {
      for (const item of todosIntermedios) {
        await eliminar.mutateAsync(item.id);
        eliminados += 1;
      }
      toast.exito(
        "Archivos intermedios limpiados",
        `Se eliminaron ${eliminados} escenas/clips temporales; tus archivos y entregas finales siguen intactos.`,
      );
    } catch (e) {
      setError(mensajeParaUsuario(e));
    } finally {
      setLimpiandoIntermedios(false);
      setConfirmarLimpiarIntermedios(false);
    }
  }

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Biblioteca del proyecto"
        descripcion="Sube uno o varios archivos en cola, importa desde enlaces y organiza tus producciones como álbumes."
        acciones={
          <Boton
            variante="secundario"
            cargando={muestra.isPending}
            onClick={() => void cargarCancionMuestra()}
          >
            <Music2 size={15} aria-hidden="true" /> Cargar canción de muestra
          </Boton>
        }
      />

      <PanelSubidaArchivos proyectoId={id} />

      {todos.length > 0 && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div
              role="tablist"
              aria-label="Filtrar biblioteca por tipo"
              className="flex flex-wrap gap-2"
            >
              {(
                [
                  ["todos", "Todos", Layers],
                  ["subidos", "Mis archivos", FolderOpen],
                  ["resultados", "Resultados finales", Sparkles],
                  ["audio", "Audios", Music],
                  ["video", "Vídeos", Film],
                  ["imagen", "Imágenes", ImageIcon],
                ] as const
              ).map(([clave, etiqueta, Icono]) => {
                const activa = categoria === clave;
                return (
                  <button
                    key={clave}
                    type="button"
                    role="tab"
                    aria-selected={activa}
                    onClick={() => setCategoria(clave)}
                    className={
                      "inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-medium transition " +
                      (activa
                        ? "bg-brand-500 text-zinc-950 shadow-sm"
                        : "bg-zinc-100 dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-200 dark:hover:bg-zinc-800")
                    }
                  >
                    <Icono size={13} aria-hidden="true" />
                    <span>{etiqueta}</span>
                    <span
                      className={
                        "rounded-full px-1.5 py-0.5 text-[11px] tabular-nums " +
                        (activa
                          ? "bg-zinc-950/15 text-zinc-950"
                          : "bg-zinc-200 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400")
                      }
                    >
                      {conteos[clave]}
                    </span>
                  </button>
                );
              })}
            </div>

            <div
              className="inline-flex rounded-xl border border-zinc-200 dark:border-zinc-800 p-0.5 bg-zinc-100/70 dark:bg-zinc-900"
              role="group"
              aria-label="Modo de visualización"
            >
              <button
                type="button"
                onClick={() => setVista("album")}
                className={
                  "inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-medium transition " +
                  (vista === "album"
                    ? "bg-white dark:bg-zinc-800 text-zinc-900 dark:text-white shadow-xs"
                    : "text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200")
                }
              >
                <LayoutGrid size={13} aria-hidden="true" /> Álbumes
              </button>
              <button
                type="button"
                onClick={() => setVista("lista")}
                className={
                  "inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-medium transition " +
                  (vista === "lista"
                    ? "bg-white dark:bg-zinc-800 text-zinc-900 dark:text-white shadow-xs"
                    : "text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200")
                }
              >
                <List size={13} aria-hidden="true" /> Todos sueltos
              </button>
            </div>
          </div>

          <div className="grid sm:grid-cols-[1fr_200px] gap-3">
            <Campo
              etiqueta="Buscar archivo"
              type="search"
              placeholder="Filtrar por nombre…"
              value={filtro}
              onChange={(e) => setFiltro(e.target.value)}
            />
            <Selector etiqueta="Origen" value={origen} onChange={(e) => setOrigen(e.target.value)}>
              <option value="">Todos</option>
              <option value="UPLOADED">Subidos / importados</option>
              <option value="GENERATED">Generados por IA</option>
            </Selector>
          </div>
        </div>
      )}

      {error && <Aviso tono="error">{error}</Aviso>}

      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {principales.length > 0 && (
          <div data-tour="biblioteca" className="grid xl:grid-cols-2 gap-4 items-start">
            {vista === "album" && !mostrarTodoDirecto
              ? albumes.map((album) => (
                  <TarjetaAlbum
                    key={album.clave}
                    album={album}
                    proyectoId={id}
                    alPedirEliminar={setPorEliminar}
                  />
                ))
              : principales.map((a) => (
                  <TarjetaArchivo
                    key={a.id}
                    activo={a}
                    proyectoId={id}
                    alPedirEliminar={setPorEliminar}
                  />
                ))}
          </div>
        )}

        {intermedios.length > 0 && (
          <details className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-950/40 p-4 space-y-3">
            <summary className="cursor-pointer text-sm font-medium text-zinc-700 dark:text-zinc-300 flex flex-wrap items-center justify-between gap-2 select-none">
              <span className="flex items-center gap-2">
                <Layers
                  size={15}
                  className="text-brand-600 dark:text-brand-400"
                  aria-hidden="true"
                />
                <span>Escenas y archivos intermedios de IA ({intermedios.length})</span>
              </span>
              <span className="text-xs text-zinc-500">
                Clips e imágenes de pasos intermedios (no afectan tu entrega final)
              </span>
            </summary>
            <div className="flex justify-end pt-1">
              <Boton
                variante="secundario"
                className="text-xs px-3 py-1.5"
                onClick={() => setConfirmarLimpiarIntermedios(true)}
              >
                <Trash2 size={13} aria-hidden="true" /> Limpiar intermedios (
                {todosIntermedios.length})
              </Boton>
            </div>
            <div className="grid xl:grid-cols-2 gap-4">
              {intermedios.map((a) => (
                <TarjetaArchivo
                  key={a.id}
                  activo={a}
                  proyectoId={id}
                  alPedirEliminar={setPorEliminar}
                />
              ))}
            </div>
          </details>
        )}

        {todos.length > 0 && filtrados.length === 0 && (
          <p className="text-sm text-zinc-500 text-center py-6">
            Ningún archivo coincide con el filtro actual.
          </p>
        )}

        {todos.length === 0 && (
          <EstadoVacio
            icono={<FolderOpen size={26} aria-hidden="true" />}
            titulo="Todavía no hay archivos"
            descripcion="Arrastra tu canción, pega un enlace arriba o carga nuestra pista de muestra para empezar en 1 segundo."
            textoAccion="Cargar canción de muestra"
            alAccionar={() => void cargarCancionMuestra()}
          />
        )}
      </ResultadoConsulta>

      <DialogoConfirmacion
        abierto={Boolean(porEliminar)}
        titulo="Eliminar archivo"
        mensaje={`¿Seguro que quieres eliminar "${porEliminar?.nombre ?? ""}" del proyecto?`}
        detalles={[
          "Se borrará el archivo del almacenamiento.",
          "Si un proceso activo lo está usando, el backend impedirá borrarlo.",
        ]}
        textoConfirmar="Sí, eliminar"
        ocupado={eliminar.isPending}
        alCancelar={() => setPorEliminar(null)}
        alConfirmar={async () => {
          if (!porEliminar) return;
          try {
            await eliminar.mutateAsync(porEliminar.id);
            toast.exito("Archivo eliminado", porEliminar.nombre);
          } catch (e) {
            setError(mensajeParaUsuario(e));
          } finally {
            setPorEliminar(null);
          }
        }}
      />

      <DialogoConfirmacion
        abierto={confirmarLimpiarIntermedios}
        titulo="Limpiar escenas y archivos intermedios"
        mensaje={`¿Eliminar los ${todosIntermedios.length} archivos temporales de IA (clips e imágenes de escenas) de este proyecto?`}
        detalles={[
          "Tus archivos subidos y tus entregas finales (videoclips, karaokes y mezclas) NO se borran.",
          "Libera espacio y deja la biblioteca completamente limpia.",
        ]}
        textoConfirmar="Sí, limpiar intermedios"
        ocupado={limpiandoIntermedios}
        alCancelar={() => setConfirmarLimpiarIntermedios(false)}
        alConfirmar={() => void limpiarTodosIntermedios()}
      />
    </section>
  );
}
