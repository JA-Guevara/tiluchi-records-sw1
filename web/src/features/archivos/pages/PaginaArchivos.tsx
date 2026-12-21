import { useState } from "react";
import { useParams } from "react-router";
import { FolderOpen, Scissors, Trash2 } from "lucide-react";
import { useArchivos, useSubirActivo, useEliminarActivo, useRecortar } from "../api/archivos";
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
  Formulario,
  Campo,
  Selector,
  Boton,
  Aviso,
  DialogoConfirmacion,
  EstadoVacio,
  Insignia,
  ZonaArrastre,
  useToast,
  valor,
  numero,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";

export function PaginaArchivos() {
  const id = useParams().proyectoId ?? "";
  const q = useArchivos(id);
  const subir = useSubirActivo(id);
  const eliminar = useEliminarActivo(id);
  const recortar = useRecortar(id);
  const toast = useToast();
  const [archivo, setArchivo] = useState<File | null>(null);
  const [tipo, setTipo] = useState<TipoSubida>("ORIGINAL_AUDIO");
  const [tipoDetectado, setTipoDetectado] = useState(false);
  const [progreso, setProgreso] = useState(0);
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

  const filtrados = q.data?.filter(
    (a) =>
      a.nombre_archivo.toLowerCase().includes(filtro.toLowerCase()) &&
      (!origen || a.origen === origen),
  );

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Biblioteca del proyecto"
        descripcion="Arrastra tu canción, vídeo o foto; detectamos automáticamente para qué sirve."
      />

      <Panel data-tour="subir-archivo" className="space-y-4">
        <form onSubmit={(e) => void subirArchivo(e)} className="space-y-4">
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
            <option value="UPLOADED">Subidos por ti</option>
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
                  <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 px-3 py-2">
                    <summary className="cursor-pointer text-xs font-medium text-zinc-600 dark:text-zinc-300 flex items-center gap-1.5">
                      <Scissors size={13} aria-hidden="true" /> Recortar inicio y fin
                    </summary>
                    <div className="mt-3">
                      <Formulario
                        texto="Guardar recorte"
                        enviar={(d) =>
                          recortar.mutateAsync({
                            activo_id: a.id,
                            body: {
                              inicio_segundos: numero(d, "inicio"),
                              fin_segundos: numero(d, "fin"),
                              nombre_salida: valor(d, "nombre") || null,
                            },
                          })
                        }
                      >
                        <div className="grid grid-cols-2 gap-2">
                          <Campo
                            etiqueta="Inicio (s)"
                            name="inicio"
                            type="number"
                            step="0.01"
                            min="0"
                            defaultValue="0"
                            required
                          />
                          <Campo
                            etiqueta="Fin (s)"
                            name="fin"
                            type="number"
                            step="0.01"
                            min="0.01"
                            max={a.duracion_segundos}
                            defaultValue={a.duracion_segundos}
                            required
                          />
                        </div>
                        <Campo
                          etiqueta="Nombre del recorte (opcional)"
                          name="nombre"
                          placeholder="Ej.: estribillo.wav"
                        />
                      </Formulario>
                    </div>
                  </details>
                )}
              </Panel>
            );
          })}
        </div>
        {q.data?.length === 0 && (
          <EstadoVacio
            icono={<FolderOpen size={26} aria-hidden="true" />}
            titulo="Todavía no hay archivos"
            descripcion="Arrastra tu primera canción, vídeo o foto en la zona superior para empezar a producir."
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
