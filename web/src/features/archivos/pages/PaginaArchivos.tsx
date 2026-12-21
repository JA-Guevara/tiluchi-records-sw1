import { useState } from "react";
import { useParams } from "react-router";
import { FolderOpen, Link2, Music2, Trash2, UploadCloud } from "lucide-react";
import {
  useArchivos,
  useCargarMuestra,
  useEliminarActivo,
  useImportarEnlace,
  useSubirActivo,
} from "../api/archivos";
import { RecortadorOnda } from "../components/RecortadorOnda";
import { VistaActivo } from "../components/VistaActivo";
import {
  etiquetaEstadoActivo,
  etiquetaTipoActivo,
  formatearDuracion,
  formatearTamano,
  sugerirTipoArchivo,
  type TipoSubida,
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
  TarjetaOpcion,
  ZonaArrastre,
  useToast,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";

type ModoIngreso = "equipo" | "enlace";

export function PaginaArchivos() {
  const id = useParams().proyectoId ?? "";
  const q = useArchivos(id);
  const subir = useSubirActivo(id);
  const importar = useImportarEnlace(id);
  const muestra = useCargarMuestra(id);
  const eliminar = useEliminarActivo(id);
  const toast = useToast();

  const [pestana, setPestana] = useState<ModoIngreso>("equipo");
  const [archivo, setArchivo] = useState<File | null>(null);
  const [tipo, setTipo] = useState<TipoSubida>("ORIGINAL_AUDIO");
  const [tipoDetectado, setTipoDetectado] = useState(false);
  const [progreso, setProgreso] = useState(0);

  const [urlEnlace, setUrlEnlace] = useState("");
  const [modoEnlace, setModoEnlace] = useState<"audio" | "video">("audio");
  const [nombreEnlace, setNombreEnlace] = useState("");

  const [filtro, setFiltro] = useState("");
  const [origen, setOrigen] = useState("");
  const [error, setError] = useState("");
  const [porEliminar, setPorEliminar] = useState<{ id: string; nombre: string } | null>(null);

  function elegirArchivo(nuevo: File | null) {
    setArchivo(nuevo);
    setError("");
    if (nuevo) {
      setTipo(sugerirTipoArchivo(nuevo));
      setTipoDetectado(true);
    } else {
      setTipoDetectado(false);
    }
  }

  async function subirArchivo(e: React.FormEvent) {
    e.preventDefault();
    if (!archivo || !archivo.size) {
      setError("Selecciona o arrastra un archivo primero.");
      return;
    }
    setError("");
    setProgreso(0);
    try {
      await subir.mutateAsync({ archivo, tipo, progreso: setProgreso });
      toast.exito("Archivo listo", archivo.name);
      setArchivo(null);
      setTipoDetectado(false);
      setProgreso(0);
    } catch (err) {
      const msg = mensajeParaUsuario(err);
      setError(msg);
      toast.error("No se pudo subir", msg);
    }
  }

  async function importarDesdeEnlace(e: React.FormEvent) {
    e.preventDefault();
    if (!urlEnlace.trim()) {
      setError("Pega un enlace HTTP o HTTPS válido.");
      return;
    }
    setError("");
    try {
      const res = await importar.mutateAsync({
        url: urlEnlace.trim(),
        modo: modoEnlace,
        nombre_opcional: nombreEnlace.trim() || null,
      });
      toast.exito("Enlace importado", res.nombre_archivo);
      setUrlEnlace("");
      setNombreEnlace("");
    } catch (err) {
      const msg = mensajeParaUsuario(err);
      setError(msg);
      toast.error("No se pudo importar el enlace", msg);
    }
  }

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

  const filtrados = q.data?.filter(
    (a) =>
      a.nombre_archivo.toLowerCase().includes(filtro.toLowerCase()) &&
      (!origen || a.origen === origen),
  );

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Biblioteca del proyecto"
        descripcion="Sube desde tu equipo, importa directamente desde un enlace o carga una canción de muestra."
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

      <Panel data-tour="subir-archivo" className="space-y-4">
        <div
          role="tablist"
          aria-label="Cómo agregar archivos"
          className="flex flex-wrap gap-2 border-b border-zinc-200 dark:border-zinc-800 pb-3"
        >
          {(
            [
              ["equipo", "Subir desde equipo", UploadCloud],
              ["enlace", "Importar desde enlace", Link2],
            ] as const
          ).map(([clave, etiqueta, Icono]) => {
            const activa = pestana === clave;
            return (
              <button
                key={clave}
                type="button"
                role="tab"
                aria-selected={activa}
                onClick={() => {
                  setPestana(clave);
                  setError("");
                }}
                className={
                  "inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition " +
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

        {pestana === "equipo" ? (
          <form onSubmit={(e) => void subirArchivo(e)} className="space-y-4 animate-aparecer">
            <ZonaArrastre
              etiqueta="Archivo"
              ayuda="Suelta aquí tu audio (MP3, WAV), vídeo (MP4) o imagen (JPG, PNG), o haz clic para elegir."
              accept="audio/*,video/*,image/*"
              archivo={archivo}
              alElegir={elegirArchivo}
            />

            <div className="grid sm:grid-cols-[1fr_auto] gap-3 items-end">
              <Selector
                etiqueta="Uso del archivo"
                name="tipo"
                value={tipo}
                ayuda={
                  tipoDetectado
                    ? "Detectado automáticamente según tu archivo; cámbialo si lo usarás para otra cosa."
                    : "Elige una canción, vídeo o foto y completamos esto por ti."
                }
                onChange={(e) => {
                  setTipo(e.target.value as TipoSubida);
                  setTipoDetectado(false);
                }}
              >
                <option value="ORIGINAL_AUDIO">Canción / Audio original</option>
                <option value="ORIGINAL_VIDEO">Vídeo original</option>
                <option value="FACE_SWAP_SOURCE_IMAGE">Foto para reemplazo facial</option>
                <option value="FACE_SWAP_SOURCE_VIDEO">Vídeo para reemplazo facial</option>
                <option value="PROJECT_COVER_IMAGE">Portada del proyecto</option>
                <option value="STORYBOARD_SCENE_IMAGE">Imagen para escena de videoclip</option>
                <option value="RECORDED_TAKE">Grabación de voz</option>
              </Selector>

              <Boton type="submit" cargando={subir.isPending} disabled={!archivo}>
                Subir archivo
              </Boton>
            </div>

            {subir.isPending && (
              <div
                className="space-y-1"
                role="progressbar"
                aria-valuenow={progreso}
                aria-valuemax={100}
              >
                <div className="flex justify-between text-xs text-zinc-500">
                  <span className="truncate">Subiendo {archivo?.name}…</span>
                  <span className="font-semibold text-brand-600 dark:text-brand-400">
                    {Math.round(progreso)} %
                  </span>
                </div>
                <div className="h-2 w-full rounded-full bg-zinc-200 dark:bg-zinc-800 overflow-hidden">
                  <div
                    className="h-full bg-brand-500 transition-all duration-150"
                    style={{ width: `${Math.min(100, Math.max(4, progreso))}%` }}
                  />
                </div>
              </div>
            )}
          </form>
        ) : (
          <form
            onSubmit={(e) => void importarDesdeEnlace(e)}
            className="space-y-4 animate-aparecer"
          >
            <Campo
              etiqueta="Enlace de audio o vídeo"
              type="url"
              value={urlEnlace}
              onChange={(e) => setUrlEnlace(e.target.value)}
              placeholder="https://... (enlace directo MP3/MP4, SoundCloud, Vimeo, Archive.org, YouTube)"
              ayuda="Validamos el enlace de forma segura (sin redirecciones internas) y lo dejamos listo en tu biblioteca."
              required
            />

            <div
              className="grid sm:grid-cols-2 gap-2.5"
              role="radiogroup"
              aria-label="Formato a importar"
            >
              <TarjetaOpcion
                titulo="Solo audio (canción)"
                descripcion="Extrae el audio listo para Karaoke o Videoclip."
                seleccionada={modoEnlace === "audio"}
                alElegir={() => setModoEnlace("audio")}
              />
              <TarjetaOpcion
                titulo="Vídeo completo"
                descripcion="Importa el vídeo (hasta 720p) para Reemplazo Facial o edición."
                seleccionada={modoEnlace === "video"}
                alElegir={() => setModoEnlace("video")}
              />
            </div>

            <div className="grid sm:grid-cols-[1fr_auto] gap-3 items-end">
              <Campo
                etiqueta="Nombre personalizado (opcional)"
                value={nombreEnlace}
                onChange={(e) => setNombreEnlace(e.target.value)}
                placeholder="Ej.: mi_pista_acustica"
              />
              <Boton type="submit" cargando={importar.isPending} disabled={!urlEnlace.trim()}>
                <Link2 size={15} aria-hidden="true" /> Importar enlace
              </Boton>
            </div>
          </form>
        )}
      </Panel>

      {(q.data?.length ?? 0) > 0 && (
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
      )}

      {error && <Aviso tono="error">{error}</Aviso>}

      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        <div data-tour="biblioteca" className="grid xl:grid-cols-2 gap-4">
          {filtrados?.map((a) => {
            const est = etiquetaEstadoActivo(a.estado);
            const dur = formatearDuracion(a.duracion_segundos);
            return (
              <Panel key={a.id} className="space-y-3">
                <div className="flex justify-between items-start gap-3">
                  <div className="min-w-0 space-y-1.5">
                    <h2 className="font-semibold break-all leading-snug">{a.nombre_archivo}</h2>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Insignia tono="marca">{etiquetaTipoActivo(a.tipo)}</Insignia>
                      <Insignia tono={est.tono}>{est.texto}</Insignia>
                      <span className="text-xs text-zinc-500">
                        {formatearTamano(a.tamano_bytes)}
                        {dur ? ` · ${dur}` : ""}
                      </span>
                    </div>
                  </div>
                  <Boton
                    variante="secundario"
                    className="px-2.5 py-1.5 text-xs shrink-0"
                    onClick={() => setPorEliminar({ id: a.id, nombre: a.nombre_archivo })}
                  >
                    <Trash2 size={14} aria-hidden="true" /> Eliminar
                  </Boton>
                </div>

                {a.estado === "READY" && (
                  <VistaActivo id={a.id} mime={a.tipo_mime} nombre={a.nombre_archivo} />
                )}

                {a.duracion_segundos && a.estado === "READY" && (
                  <RecortadorOnda
                    proyectoId={id}
                    activoId={a.id}
                    mime={a.tipo_mime}
                    duracionTotal={a.duracion_segundos}
                  />
                )}
              </Panel>
            );
          })}
        </div>
        {q.data?.length === 0 && (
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
    </section>
  );
}
