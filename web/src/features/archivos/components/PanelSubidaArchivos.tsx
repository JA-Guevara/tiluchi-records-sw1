import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  Film,
  Image as ImageIcon,
  Link2,
  Music,
  RotateCcw,
  UploadCloud,
  X,
} from "lucide-react";
import { subirActivoDirecto, useImportarEnlace } from "../api/archivos";
import { formatearTamano, sugerirTipoArchivo, type TipoSubida } from "../model/etiquetas";
import {
  Aviso,
  Boton,
  Campo,
  Insignia,
  Panel,
  TarjetaOpcion,
  ZonaArrastre,
  useToast,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";

type ModoIngreso = "equipo" | "enlace";

interface ItemColaSubida {
  id: string;
  archivo: File;
  tipo: TipoSubida;
  estado: "pendiente" | "preparando" | "subiendo" | "confirmando" | "listo" | "error";
  progreso: number;
  cargados: number;
  velocidadBps: number;
  error?: string;
}

const UMBRAL_ARCHIVO_GRANDE = 15 * 1024 * 1024; // 15 MB

const OPCIONES_TIPO: { valor: TipoSubida; etiqueta: string }[] = [
  { valor: "ORIGINAL_AUDIO", etiqueta: "Canción / Audio original" },
  { valor: "ORIGINAL_VIDEO", etiqueta: "Vídeo original" },
  { valor: "FACE_SWAP_SOURCE_IMAGE", etiqueta: "Foto para reemplazo facial" },
  { valor: "FACE_SWAP_SOURCE_VIDEO", etiqueta: "Vídeo para reemplazo facial" },
  { valor: "PROJECT_COVER_IMAGE", etiqueta: "Portada del proyecto" },
  { valor: "STORYBOARD_SCENE_IMAGE", etiqueta: "Imagen para escena de videoclip" },
  { valor: "RECORDED_TAKE", etiqueta: "Grabación de voz" },
];

function IconoTipoArchivo({ mime }: { mime: string }) {
  if (mime.startsWith("video/")) {
    return <Film size={16} className="text-sky-500 shrink-0" aria-hidden="true" />;
  }
  if (mime.startsWith("image/")) {
    return <ImageIcon size={16} className="text-amber-500 shrink-0" aria-hidden="true" />;
  }
  return <Music size={16} className="text-brand-500 shrink-0" aria-hidden="true" />;
}

/**
 * Panel aislado de subida múltiple e importación por enlace.
 * Al mantener el estado de progreso aquí, las tarjetas de la biblioteca debajo
 * no se vuelven a renderizar durante la transferencia.
 */
export function PanelSubidaArchivos({ proyectoId }: { proyectoId: string }) {
  const cache = useQueryClient();
  const importar = useImportarEnlace(proyectoId);
  const toast = useToast();

  const [pestana, setPestana] = useState<ModoIngreso>("equipo");
  const [cola, setCola] = useState<ItemColaSubida[]>([]);
  const [urlEnlace, setUrlEnlace] = useState("");
  const [modoEnlace, setModoEnlace] = useState<"audio" | "video">("audio");
  const [nombreEnlace, setNombreEnlace] = useState("");
  const [errorGeneral, setErrorGeneral] = useState("");

  const colaRef = useRef<ItemColaSubida[]>([]);
  const activosRef = useRef(0);
  const controladoresRef = useRef<Map<string, AbortController>>(new Map());
  const seqRef = useRef(0);

  function actualizarCola(transformar: (prev: ItemColaSubida[]) => ItemColaSubida[]) {
    const siguiente = transformar(colaRef.current);
    colaRef.current = siguiente;
    setCola(siguiente);
  }

  function agregarArchivos(nuevos: File[]) {
    setErrorGeneral("");
    const validos = nuevos.filter((f) => f.size > 0);
    if (validos.length === 0) return;
    actualizarCola((prev) => [
      ...prev.filter((x) => x.estado !== "listo"),
      ...validos.map((archivo) => {
        seqRef.current += 1;
        return {
          id: `subida-${seqRef.current}-${archivo.name}`,
          archivo,
          tipo: sugerirTipoArchivo(archivo),
          estado: "pendiente" as const,
          progreso: 0,
          cargados: 0,
          velocidadBps: 0,
        };
      }),
    ]);
  }

  function cambiarTipo(itemId: string, tipo: TipoSubida) {
    actualizarCola((prev) => prev.map((x) => (x.id === itemId ? { ...x, tipo } : x)));
  }

  function quitarItem(itemId: string) {
    const ctrl = controladoresRef.current.get(itemId);
    if (ctrl) {
      ctrl.abort();
      controladoresRef.current.delete(itemId);
    }
    actualizarCola((prev) => prev.filter((x) => x.id !== itemId));
  }

  function lanzarSiguiente() {
    // Si hay un archivo grande (>15 MB) subiendo, priorizamos 1 a la vez para no saturar el ancho de banda.
    const hayGrandeActivo = colaRef.current.some(
      (x) =>
        (x.estado === "preparando" || x.estado === "subiendo" || x.estado === "confirmando") &&
        x.archivo.size > UMBRAL_ARCHIVO_GRANDE,
    );
    const maxConcurrencia = hayGrandeActivo ? 1 : 2;

    while (activosRef.current < maxConcurrencia) {
      const siguiente = colaRef.current.find((x) => x.estado === "pendiente");
      if (!siguiente) break;
      if (activosRef.current > 0 && siguiente.archivo.size > UMBRAL_ARCHIVO_GRANDE) {
        break;
      }

      activosRef.current += 1;
      const ctrl = new AbortController();
      controladoresRef.current.set(siguiente.id, ctrl);

      actualizarCola((prev) =>
        prev.map((x) =>
          x.id === siguiente.id
            ? {
                ...x,
                estado: "preparando",
                progreso: 0,
                cargados: 0,
                velocidadBps: 0,
                error: undefined,
              }
            : x,
        ),
      );

      void ejecutarUno(siguiente.id, siguiente.archivo, siguiente.tipo, ctrl);
    }
  }

  async function ejecutarUno(
    itemId: string,
    archivo: File,
    tipo: TipoSubida,
    ctrl: AbortController,
  ) {
    try {
      await subirActivoDirecto(proyectoId, {
        archivo,
        tipo,
        senal: ctrl.signal,
        progreso: (pct, cargados, _total, velocidadBps) => {
          actualizarCola((prev) =>
            prev.map((x) =>
              x.id === itemId
                ? {
                    ...x,
                    estado: pct >= 100 ? "confirmando" : "subiendo",
                    progreso: pct,
                    cargados: cargados ?? x.cargados,
                    velocidadBps: velocidadBps ?? x.velocidadBps,
                  }
                : x,
            ),
          );
        },
      });

      await Promise.all([
        cache.invalidateQueries({ queryKey: ["archivos", proyectoId] }),
        cache.invalidateQueries({ queryKey: ["proyectos"] }),
      ]);

      toast.exito("Archivo listo", archivo.name);
      actualizarCola((prev) => {
        const marcados = prev.map((x) =>
          x.id === itemId
            ? { ...x, estado: "listo" as const, progreso: 100, cargados: archivo.size }
            : x,
        );
        // Si solo había 1 archivo y ya terminó, dejamos la zona limpia inmediatamente.
        if (marcados.length === 1 && marcados[0].estado === "listo") {
          return [];
        }
        return marcados;
      });
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        toast.info("Subida cancelada", archivo.name);
        actualizarCola((prev) => prev.filter((x) => x.id !== itemId));
      } else {
        const msg = mensajeParaUsuario(err);
        toast.error("No se pudo subir", `${archivo.name}: ${msg}`);
        actualizarCola((prev) =>
          prev.map((x) => (x.id === itemId ? { ...x, estado: "error", error: msg } : x)),
        );
      }
    } finally {
      controladoresRef.current.delete(itemId);
      activosRef.current = Math.max(0, activosRef.current - 1);
      lanzarSiguiente();
    }
  }

  function iniciarSubidaCola(e: React.FormEvent) {
    e.preventDefault();
    const pendientes = colaRef.current.filter((x) => x.estado === "pendiente");
    if (pendientes.length === 0) {
      setErrorGeneral("Selecciona o arrastra al menos un archivo primero.");
      return;
    }
    setErrorGeneral("");
    lanzarSiguiente();
  }

  function reintentarItem(itemId: string) {
    actualizarCola((prev) =>
      prev.map((x) =>
        x.id === itemId
          ? { ...x, estado: "pendiente", progreso: 0, cargados: 0, error: undefined }
          : x,
      ),
    );
    lanzarSiguiente();
  }

  async function importarDesdeEnlace(e: React.FormEvent) {
    e.preventDefault();
    if (!urlEnlace.trim()) {
      setErrorGeneral("Pega un enlace HTTP o HTTPS válido.");
      return;
    }
    setErrorGeneral("");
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
      setErrorGeneral(msg);
      toast.error("No se pudo importar el enlace", msg);
    }
  }

  const pendientes = cola.filter((x) => x.estado === "pendiente").length;
  const enProgreso = cola.filter(
    (x) => x.estado === "preparando" || x.estado === "subiendo" || x.estado === "confirmando",
  ).length;
  const completados = cola.filter((x) => x.estado === "listo").length;

  return (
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
                setErrorGeneral("");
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
        <form onSubmit={iniciarSubidaCola} className="space-y-4 animate-aparecer">
          <ZonaArrastre
            etiqueta="Archivo"
            ayuda="Suelta uno o varios archivos (MP3, WAV, MP4, JPG, PNG) o haz clic para elegir. Se suben en cola optimizada sin trabar la página."
            accept="audio/*,video/*,image/*"
            multiple
            cantidadEnCola={cola.length}
            alElegirVarios={agregarArchivos}
          />

          {cola.length > 0 && (
            <div className="space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-medium text-zinc-600 dark:text-zinc-400">
                  Cola de subida ({cola.length} {cola.length === 1 ? "archivo" : "archivos"})
                  {enProgreso > 0 ? ` · ${enProgreso} transfiriendo` : ""}
                </p>
                <div className="flex items-center gap-2">
                  {completados > 0 && (
                    <button
                      type="button"
                      onClick={() =>
                        actualizarCola((prev) => prev.filter((x) => x.estado !== "listo"))
                      }
                      className="text-xs text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200"
                    >
                      Limpiar completados
                    </button>
                  )}
                  <Boton
                    type="submit"
                    disabled={pendientes === 0}
                    cargando={enProgreso > 0 && pendientes === 0}
                  >
                    {pendientes > 1 ? `Subir ${pendientes} archivos` : "Subir archivo"}
                  </Boton>
                </div>
              </div>

              <ul className="space-y-2">
                {cola.map((item) => {
                  const activoItem =
                    item.estado === "preparando" ||
                    item.estado === "subiendo" ||
                    item.estado === "confirmando";
                  const bloqueado = activoItem || item.estado === "listo";
                  return (
                    <li
                      key={item.id}
                      className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-950/40 p-3 space-y-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2 min-w-0 flex-1">
                          <IconoTipoArchivo mime={item.archivo.type} />
                          <span className="text-sm font-medium truncate">{item.archivo.name}</span>
                          <span className="text-xs text-zinc-500 shrink-0">
                            {formatearTamano(item.archivo.size)}
                          </span>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          <select
                            aria-label={`Uso de ${item.archivo.name}`}
                            value={item.tipo}
                            disabled={bloqueado}
                            onChange={(e) => cambiarTipo(item.id, e.target.value as TipoSubida)}
                            className="rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-2.5 py-1 text-xs disabled:opacity-60"
                          >
                            {OPCIONES_TIPO.map((op) => (
                              <option key={op.valor} value={op.valor}>
                                {op.etiqueta}
                              </option>
                            ))}
                          </select>

                          {item.estado === "listo" && (
                            <Insignia tono="exito">
                              <CheckCircle2 size={12} className="mr-1 inline" aria-hidden="true" />
                              Listo
                            </Insignia>
                          )}

                          {item.estado === "error" && (
                            <Boton
                              variante="secundario"
                              className="px-2.5 py-1 text-xs"
                              onClick={() => reintentarItem(item.id)}
                            >
                              <RotateCcw size={12} aria-hidden="true" /> Reintentar
                            </Boton>
                          )}

                          {activoItem && (
                            <Boton
                              variante="secundario"
                              className="px-2.5 py-1 text-xs"
                              onClick={() => quitarItem(item.id)}
                            >
                              Cancelar
                            </Boton>
                          )}

                          {!activoItem && (
                            <button
                              type="button"
                              aria-label={`Quitar ${item.archivo.name}`}
                              onClick={() => quitarItem(item.id)}
                              className="rounded-lg p-1 text-zinc-500 hover:bg-zinc-200 dark:hover:bg-zinc-800"
                            >
                              <X size={14} aria-hidden="true" />
                            </button>
                          )}
                        </div>
                      </div>

                      {activoItem && (
                        <div
                          className="space-y-1"
                          role="progressbar"
                          aria-valuenow={item.progreso}
                          aria-valuemin={0}
                          aria-valuemax={100}
                        >
                          <div className="flex justify-between text-xs text-zinc-500">
                            <span>
                              {item.estado === "preparando"
                                ? "Conectando y preparando subida…"
                                : item.estado === "confirmando"
                                  ? "Verificando archivo en el servidor…"
                                  : `${formatearTamano(item.cargados)} de ${formatearTamano(item.archivo.size)}${
                                      item.velocidadBps > 0
                                        ? ` · ${formatearTamano(item.velocidadBps)}/s`
                                        : ""
                                    }`}
                            </span>
                            <span className="font-semibold text-brand-600 dark:text-brand-400 tabular-nums">
                              {item.progreso} %
                            </span>
                          </div>
                          <div className="h-2 w-full rounded-full bg-zinc-200 dark:bg-zinc-800 overflow-hidden">
                            <div
                              className={
                                "h-full rounded-full bg-brand-500 transition-all duration-150 " +
                                (item.estado === "preparando" || item.estado === "confirmando"
                                  ? "animate-pulse"
                                  : "")
                              }
                              style={{ width: `${Math.min(100, Math.max(4, item.progreso))}%` }}
                            />
                          </div>
                        </div>
                      )}

                      {item.error && <p className="text-xs text-red-500">{item.error}</p>}
                    </li>
                  );
                })}
              </ul>
            </div>
          )}
        </form>
      ) : (
        <form onSubmit={(e) => void importarDesdeEnlace(e)} className="space-y-4 animate-aparecer">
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

      {errorGeneral && <Aviso tono="error">{errorGeneral}</Aviso>}
    </Panel>
  );
}
