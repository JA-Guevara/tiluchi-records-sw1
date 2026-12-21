import { useEffect, useState } from "react";
import { useParams, Link } from "react-router";
import { Disc3, Mic, Sparkles, SplitSquareVertical } from "lucide-react";
import { ActivoSelector, useArchivos } from "@/features/archivos";
import { ProcesoPanel } from "@/features/procesos";
import { mensajeParaUsuario } from "@/shared/api/errores";
import {
  Aviso,
  Boton,
  Campo,
  Encabezado,
  Formulario,
  Insignia,
  Panel,
  Pasos,
  Selector,
  TarjetaOpcion,
  useToast,
  valor,
  numero,
} from "@/shared/ui";
import { useSeparar, useKaraoke, useMezcla } from "../api/karaoke";
import { Grabadora } from "../components/Grabadora";
import { RevisionLetra } from "../components/RevisionLetra";
import { VistaPreviaKaraoke } from "../components/VistaPreviaKaraoke";
import {
  PLANTILLAS_KARAOKE,
  obtenerPlantilla,
  type EstiloKaraokeModelo,
} from "../model/plantillas";

const audioTipos = ["ORIGINAL_AUDIO", "ORIGINAL_VIDEO"];
const PASOS_KARAOKE = [
  "Canción y modo",
  "Letra y voz",
  "Estilo y vista previa",
  "Confirmar",
] as const;
type PestanaKaraoke = "crear" | "separar" | "cantar";
type ModoProduccionKaraoke = "karaoke_video" | "solo_letra" | "karaoke_nuevo";

export function PaginaKaraoke() {
  const id = useParams().proyectoId ?? "";
  const claveBorrador = `tiluchi-karaoke-letra-${id}`;
  const [pestana, setPestana] = useState<PestanaKaraoke>("crear");
  const [proceso, setProceso] = useState("");
  const [paso, setPaso] = useState(0);
  const [audioId, setAudioId] = useState("");
  const [modoProduccion, setModoProduccion] = useState<ModoProduccionKaraoke>("karaoke_video");
  const [transcribirDesde, setTranscribirDesde] = useState<"original" | "voz_separada">("original");
  const [calidad, setCalidad] = useState<"alta" | "rapida">("alta");
  const [idioma, setIdioma] = useState("es");
  const [pausarRevision, setPausarRevision] = useState(false);
  const [vozGuia, setVozGuia] = useState(0);
  const [letraManual, setLetraManual] = useState(() => sessionStorage.getItem(claveBorrador) ?? "");
  const [plantillaId, setPlantillaId] = useState("clasico");
  const [estilo, setEstilo] = useState<EstiloKaraokeModelo>(
    () => obtenerPlantilla("clasico").estilo,
  );
  const [volVoz, setVolVoz] = useState(1);
  const [volPista, setVolPista] = useState(0.85);
  const [errorWizard, setErrorWizard] = useState("");

  const archivos = useArchivos(id);
  const separar = useSeparar(id);
  const karaoke = useKaraoke(id);
  const mezcla = useMezcla(id);
  const toast = useToast();

  const activoSeleccionado = archivos.data?.find((a) => a.id === audioId);
  const esVideoOriginal = activoSeleccionado?.tipo === "ORIGINAL_VIDEO";
  const soloSubtitulos = modoProduccion === "solo_letra";
  const mantenerVideo =
    esVideoOriginal && (modoProduccion === "karaoke_video" || modoProduccion === "solo_letra");

  // UI-06: borrador automático de la letra manual por proyecto.
  useEffect(() => {
    if (letraManual.trim()) sessionStorage.setItem(claveBorrador, letraManual);
    else sessionStorage.removeItem(claveBorrador);
  }, [claveBorrador, letraManual]);

  function elegirPlantilla(nuevaId: string) {
    setPlantillaId(nuevaId);
    setEstilo({ ...obtenerPlantilla(nuevaId).estilo });
  }

  async function lanzarKaraoke() {
    if (!audioId) {
      setErrorWizard("Elige primero la canción en el paso 1.");
      setPaso(0);
      return;
    }
    setErrorWizard("");
    try {
      const p = await karaoke.mutateAsync({
        audio_activo_id: audioId,
        calidad_separacion: calidad,
        idioma: idioma.trim() || null,
        pausar_revision_letra: pausarRevision,
        letra_manual: letraManual.trim() || null,
        volumen_voz_guia: soloSubtitulos ? 0 : vozGuia,
        solo_subtitulos: soloSubtitulos,
        mantener_video_original: mantenerVideo,
        transcribir_desde: soloSubtitulos ? "original" : transcribirDesde,
        estilo,
      });
      setProceso(p.proceso_id);
      sessionStorage.removeItem(claveBorrador);
      toast.exito(
        soloSubtitulos ? "Vídeo con letra enviado a la cola" : "Karaoke enviado a la cola",
        pausarRevision ? "Te avisaremos cuando la letra esté lista para revisar." : undefined,
      );
    } catch (e) {
      const msg = mensajeParaUsuario(e);
      setErrorWizard(msg);
      toast.error("No se pudo iniciar el karaoke", msg);
    }
  }

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Estudio de karaoke"
        descripcion="Crea tu vídeo karaoke guiado, separa pistas instrumentales o graba y mezcla tu propia voz."
        acciones={
          <Link to="../archivos" className="text-brand-600 hover:underline text-sm font-medium">
            Biblioteca de archivos →
          </Link>
        }
      />

      {/* Pestañas claras para mostrar un solo flujo enfocado a la vez */}
      <div
        role="tablist"
        aria-label="Herramientas de karaoke"
        className="flex flex-wrap gap-2 border-b border-zinc-200 dark:border-zinc-800 pb-3"
      >
        {(
          [
            ["crear", "Crear karaoke", Sparkles],
            ["separar", "Separar pistas", SplitSquareVertical],
            ["cantar", "Cantar y mezclar", Mic],
          ] as const
        ).map(([clave, etiqueta, Icono]) => {
          const activa = pestana === clave;
          return (
            <button
              key={clave}
              type="button"
              role="tab"
              aria-selected={activa}
              onClick={() => setPestana(clave)}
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

      {pestana === "crear" && (
        <Panel data-tour="crear-karaoke" className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-semibold text-lg">Nueva producción karaoke</h2>
              <p className="text-xs text-zinc-500">
                Ya viene con ajustes recomendados: puedes crear directo o personalizar cada paso.
              </p>
            </div>
            <Insignia tono="marca">Paso {paso + 1} de 4</Insignia>
          </div>

          <Pasos pasos={PASOS_KARAOKE} actual={paso} alCambiar={setPaso} />

          {paso === 0 && (
            <div className="space-y-4 animate-aparecer">
              <ActivoSelector
                proyectoId={id}
                nombre="audio_karaoke"
                etiqueta="Canción o vídeo musical"
                tipos={audioTipos}
                seleccion={audioId}
                cambiar={setAudioId}
              />

              <div className="space-y-2" role="radiogroup" aria-label="Modo de producción">
                <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                  ¿Cómo quieres generar tu vídeo?
                </p>
                <div className="grid sm:grid-cols-3 gap-3">
                  <TarjetaOpcion
                    titulo={
                      esVideoOriginal
                        ? "Karaoke sobre tu vídeo original"
                        : "Karaoke clásico (recomendado)"
                    }
                    descripcion={
                      esVideoOriginal
                        ? "Mantiene el vídeo musical original, quita la voz y sincroniza la letra encima."
                        : "Quita la voz y genera el vídeo karaoke con subtítulos sincronizados."
                    }
                    seleccionada={modoProduccion === "karaoke_video"}
                    alElegir={() => setModoProduccion("karaoke_video")}
                  />
                  <TarjetaOpcion
                    titulo="Solo ponerle letra (sin quitar voz)"
                    descripcion="Conserva el audio y vídeo originales intactos y agrega la letra sincronizada encima."
                    seleccionada={modoProduccion === "solo_letra"}
                    alElegir={() => setModoProduccion("solo_letra")}
                  />
                  <TarjetaOpcion
                    titulo="Karaoke con fondo nuevo"
                    descripcion="Quita la voz y crea un fondo visual nuevo (color, imagen o vídeo elegido en el paso 3)."
                    seleccionada={modoProduccion === "karaoke_nuevo"}
                    alElegir={() => setModoProduccion("karaoke_nuevo")}
                  />
                </div>
              </div>

              {!soloSubtitulos && (
                <div className="space-y-2" role="radiogroup" aria-label="Calidad de separación">
                  <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                    Calidad de la pista instrumental
                  </p>
                  <div className="grid sm:grid-cols-2 gap-3">
                    <TarjetaOpcion
                      titulo="Máxima calidad (recomendado)"
                      descripcion="Separa la voz con mayor limpieza y menos eco."
                      seleccionada={calidad === "alta"}
                      alElegir={() => setCalidad("alta")}
                    />
                    <TarjetaOpcion
                      titulo="Rápido"
                      descripcion="Ideal para pruebas rápidas o borradores."
                      seleccionada={calidad === "rapida"}
                      alElegir={() => setCalidad("rapida")}
                    />
                  </div>
                </div>
              )}

              <Selector
                etiqueta="Idioma de la letra"
                value={idioma}
                onChange={(e) => setIdioma(e.target.value)}
                ayuda="Si la canción mezcla idiomas, elige detección automática."
              >
                <option value="es">Español</option>
                <option value="en">Inglés</option>
                <option value="pt">Portugués</option>
                <option value="">Detectar automáticamente</option>
              </Selector>
              {errorWizard && <Aviso tono="error">{errorWizard}</Aviso>}
            </div>
          )}

          {paso === 1 && (
            <div className="space-y-4 animate-aparecer">
              {!soloSubtitulos && (
                <div
                  className="space-y-2"
                  role="radiogroup"
                  aria-label="Fuente para reconocer la letra"
                >
                  <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                    Reconocimiento de la letra (Whisper IA)
                  </p>
                  <div className="grid sm:grid-cols-2 gap-3">
                    <TarjetaOpcion
                      titulo="Canción original antes de quitar voz (recomendado)"
                      descripcion="Reconoce versos suaves y coros completos sin que la separación recorte palabras."
                      seleccionada={transcribirDesde === "original"}
                      alElegir={() => setTranscribirDesde("original")}
                    />
                    <TarjetaOpcion
                      titulo="Solo voz aislada"
                      descripcion="Úsalo únicamente si los instrumentos tapan demasiado al cantante."
                      seleccionada={transcribirDesde === "voz_separada"}
                      alElegir={() => setTranscribirDesde("voz_separada")}
                    />
                  </div>
                </div>
              )}

              <label className="flex items-start gap-2.5 rounded-xl border border-zinc-200 dark:border-zinc-800 p-3 text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={pausarRevision}
                  onChange={(e) => setPausarRevision(e.target.checked)}
                  className="mt-1"
                />
                <span>
                  <strong>Pausar para revisar la letra antes de generar el vídeo (opcional)</strong>
                  <span className="block text-xs text-zinc-500">
                    Desactivado = automático de principio a fin. Actívalo solo si quieres editar
                    palabras antes de renderizar.
                  </span>
                </span>
              </label>

              {!soloSubtitulos && (
                <label className="block space-y-1.5 text-sm font-medium">
                  <span className="flex justify-between">
                    <span>Voz guía de apoyo</span>
                    <span className="text-brand-600 dark:text-brand-400">
                      {Math.round(vozGuia * 100)} %
                    </span>
                  </span>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    value={vozGuia}
                    onChange={(e) => setVozGuia(Number(e.target.value))}
                    className="w-full accent-brand-500"
                  />
                  <span className="block text-xs font-normal text-zinc-500">
                    0 % deja solo instrumental; 15–25 % mantiene una voz suave de referencia.
                  </span>
                </label>
              )}

              <label className="block space-y-1.5 text-sm font-medium">
                <span>Pegar letra correcta (opcional)</span>
                <textarea
                  value={letraManual}
                  onChange={(e) => setLetraManual(e.target.value)}
                  rows={4}
                  placeholder="Si ya tienes la letra exacta, pégala aquí para alinearla con el audio (se guarda borrador automático)."
                  className="w-full rounded-xl border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3.5 py-2.5 text-sm"
                />
              </label>
            </div>
          )}

          {paso === 2 && (
            <div className="space-y-4 animate-aparecer">
              {mantenerVideo && (
                <Aviso>
                  Se conservará tu vídeo musical original (
                  <strong>{activoSeleccionado?.nombre_archivo}</strong>) como fondo con los
                  subtítulos sincronizados encima.
                </Aviso>
              )}
              <div
                className="grid sm:grid-cols-3 gap-2.5"
                role="radiogroup"
                aria-label="Plantilla visual"
              >
                {PLANTILLAS_KARAOKE.map((pl) => (
                  <TarjetaOpcion
                    key={pl.id}
                    titulo={pl.nombre}
                    descripcion={pl.descripcion}
                    seleccionada={plantillaId === pl.id}
                    alElegir={() => elegirPlantilla(pl.id)}
                  />
                ))}
              </div>
              <VistaPreviaKaraoke estilo={estilo} />
              <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 p-3">
                <summary className="cursor-pointer text-sm font-medium">
                  Más opciones avanzadas de subtítulos y fondo
                </summary>
                <div className="grid sm:grid-cols-2 gap-3 mt-3">
                  <Campo
                    etiqueta="Fuente"
                    value={estilo.fuente}
                    onChange={(e) => setEstilo({ ...estilo, fuente: e.target.value })}
                  />
                  <Campo
                    etiqueta="Tamaño de letra"
                    type="number"
                    min={16}
                    max={120}
                    value={estilo.tamano_fuente}
                    onChange={(e) =>
                      setEstilo({ ...estilo, tamano_fuente: Number(e.target.value) || 44 })
                    }
                  />
                  <Campo
                    etiqueta="Color palabra activa"
                    type="color"
                    value={estilo.color_primario}
                    onChange={(e) => setEstilo({ ...estilo, color_primario: e.target.value })}
                  />
                  <Campo
                    etiqueta="Color texto"
                    type="color"
                    value={estilo.color_secundario}
                    onChange={(e) => setEstilo({ ...estilo, color_secundario: e.target.value })}
                  />
                  <Campo
                    etiqueta="Contorno"
                    type="color"
                    value={estilo.color_contorno}
                    onChange={(e) => setEstilo({ ...estilo, color_contorno: e.target.value })}
                  />
                  <Campo
                    etiqueta="Color fondo"
                    type="color"
                    value={estilo.color_fondo}
                    onChange={(e) => setEstilo({ ...estilo, color_fondo: e.target.value })}
                  />
                  <Selector
                    etiqueta="Posición"
                    value={estilo.posicion}
                    onChange={(e) =>
                      setEstilo({
                        ...estilo,
                        posicion: e.target.value as EstiloKaraokeModelo["posicion"],
                      })
                    }
                  >
                    <option value="inferior">Abajo</option>
                    <option value="centro">Centro</option>
                    <option value="superior">Arriba</option>
                  </Selector>
                  <Selector
                    etiqueta="Tipo de fondo"
                    value={estilo.tipo_fondo}
                    onChange={(e) =>
                      setEstilo({
                        ...estilo,
                        tipo_fondo: e.target.value as EstiloKaraokeModelo["tipo_fondo"],
                      })
                    }
                  >
                    <option value="color">Color sólido</option>
                    <option value="imagen">Imagen del proyecto</option>
                    <option value="video">Vídeo del proyecto</option>
                  </Selector>
                  {estilo.tipo_fondo !== "color" && (
                    <div className="sm:col-span-2">
                      <ActivoSelector
                        proyectoId={id}
                        nombre="fondo_id"
                        etiqueta="Archivo de fondo"
                        requerido={false}
                        seleccion={estilo.fondo_activo_id ?? ""}
                        cambiar={(v) => setEstilo({ ...estilo, fondo_activo_id: v || null })}
                        tipos={[
                          "PROJECT_COVER_IMAGE",
                          "STORYBOARD_SCENE_IMAGE",
                          "ORIGINAL_VIDEO",
                          "FINAL_VIDEOCLIP",
                        ]}
                      />
                    </div>
                  )}
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={estilo.resaltado_por_palabra}
                      onChange={(e) =>
                        setEstilo({ ...estilo, resaltado_por_palabra: e.target.checked })
                      }
                    />
                    Resaltar por palabra
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={estilo.cuenta_regresiva}
                      onChange={(e) => setEstilo({ ...estilo, cuenta_regresiva: e.target.checked })}
                    />
                    Cuenta regresiva
                  </label>
                  <label className="flex items-center gap-2 text-sm sm:col-span-2">
                    <input
                      type="checkbox"
                      checked={estilo.mostrar_traduccion}
                      onChange={(e) =>
                        setEstilo({ ...estilo, mostrar_traduccion: e.target.checked })
                      }
                    />
                    Mostrar traducción debajo de la letra
                  </label>
                </div>
              </details>
            </div>
          )}

          {paso === 3 && (
            <div className="space-y-4 animate-aparecer">
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950/60 p-4 text-sm space-y-1.5">
                <p>
                  <strong>Modo:</strong>{" "}
                  {soloSubtitulos
                    ? mantenerVideo
                      ? "Solo ponerle letra sobre tu vídeo original (sin quitar voz)"
                      : "Solo ponerle letra (sin quitar voz)"
                    : mantenerVideo
                      ? "Karaoke sobre tu vídeo musical original"
                      : "Karaoke con fondo nuevo"}
                </p>
                <p>
                  <strong>Reconocimiento de letra:</strong>{" "}
                  {soloSubtitulos || transcribirDesde === "original"
                    ? "Audio original completo (recomendado)"
                    : "Voz aislada"}{" "}
                  · <strong>Revisión:</strong>{" "}
                  {pausarRevision ? "Pausar antes del vídeo" : "Automática sin pausa"}
                </p>
                <p>
                  {!soloSubtitulos && (
                    <>
                      <strong>Separación:</strong>{" "}
                      {calidad === "alta" ? "Máxima calidad" : "Rápido"} ·{" "}
                      <strong>Voz guía:</strong> {Math.round(vozGuia * 100)} % ·{" "}
                    </>
                  )}
                  <strong>Plantilla:</strong> {obtenerPlantilla(plantillaId).nombre}
                </p>
              </div>
              <VistaPreviaKaraoke estilo={estilo} />
              {!audioId && (
                <p className="text-xs text-amber-600 dark:text-amber-400">
                  Falta: selecciona una canción en el paso 1 para habilitar la generación.
                </p>
              )}
              {errorWizard && <Aviso tono="error">{errorWizard}</Aviso>}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-zinc-200 dark:border-zinc-800">
            <Boton
              variante="secundario"
              disabled={paso === 0}
              onClick={() => setPaso((s) => Math.max(0, s - 1))}
            >
              Anterior
            </Boton>
            <div className="flex flex-wrap gap-2">
              {paso === 0 && audioId && (
                <Boton
                  variante="secundario"
                  cargando={karaoke.isPending}
                  onClick={() => void lanzarKaraoke()}
                >
                  Crear ahora (recomendado)
                </Boton>
              )}
              {paso < PASOS_KARAOKE.length - 1 ? (
                <Boton onClick={() => setPaso((s) => Math.min(PASOS_KARAOKE.length - 1, s + 1))}>
                  Siguiente
                </Boton>
              ) : (
                <Boton
                  cargando={karaoke.isPending}
                  disabled={!audioId}
                  onClick={() => void lanzarKaraoke()}
                >
                  Generar karaoke
                </Boton>
              )}
            </div>
          </div>
        </Panel>
      )}

      {pestana === "separar" && (
        <Panel data-tour="separar" className="max-w-2xl space-y-3 animate-aparecer">
          <div>
            <h2 className="font-semibold text-lg">Separar voz e instrumental</h2>
            <p className="text-xs text-zinc-500">
              Obtén la pista instrumental y la pista vocal por separado sin generar subtítulos.
            </p>
          </div>
          <Formulario
            texto="Separar audio"
            enviar={async (d) => {
              const p = await separar.mutateAsync({
                audio_activo_id: valor(d, "audio"),
                calidad_separacion: valor(d, "calidad") as "alta" | "rapida",
              });
              setProceso(p.proceso_id);
              toast.exito("Separación encolada");
            }}
          >
            <ActivoSelector
              proyectoId={id}
              nombre="audio"
              etiqueta="Audio original"
              tipos={audioTipos}
            />
            <Selector
              etiqueta="Calidad"
              name="calidad"
              ayuda="Máxima calidad logra una pista más limpia; Rápido demora menos."
            >
              <option value="alta">Máxima calidad (recomendado)</option>
              <option value="rapida">Rápido</option>
            </Selector>
          </Formulario>
        </Panel>
      )}

      {pestana === "cantar" && (
        <div className="grid lg:grid-cols-2 gap-4 items-start animate-aparecer">
          <Grabadora proyectoId={id} />

          <Panel className="space-y-3">
            <div className="flex items-center gap-2">
              <Disc3 size={18} className="text-brand-600 dark:text-brand-400" aria-hidden="true" />
              <h2 className="font-semibold text-lg">Mezcla final</h2>
            </div>
            <p className="text-xs text-zinc-500">
              Combina tu toma grabada con la pista instrumental y ajusta los volúmenes.
            </p>
            <Formulario
              texto="Generar mezcla"
              enviar={async (d) => {
                const p = await mezcla.mutateAsync({
                  instrumental_activo_id: valor(d, "instrumental"),
                  toma_activo_id: valor(d, "toma"),
                  volumen_voz: volVoz,
                  volumen_pista: volPista,
                  desfase_ms: numero(d, "desfase") || 0,
                });
                setProceso(p.proceso_id);
                toast.exito("Mezcla encolada");
              }}
            >
              <ActivoSelector
                proyectoId={id}
                nombre="instrumental"
                etiqueta="Pista instrumental"
                tipos={["INSTRUMENTAL_STEM"]}
              />
              <ActivoSelector
                proyectoId={id}
                nombre="toma"
                etiqueta="Tu grabación de voz"
                tipos={["RECORDED_TAKE"]}
              />
              <div className="space-y-3">
                <label className="block text-sm font-medium space-y-1">
                  <span className="flex justify-between">
                    <span>Volumen de tu voz</span>
                    <span className="text-brand-600 dark:text-brand-400">
                      {Math.round(volVoz * 100)} %
                    </span>
                  </span>
                  <input
                    type="range"
                    min={0}
                    max={2}
                    step={0.05}
                    value={volVoz}
                    onChange={(e) => setVolVoz(Number(e.target.value))}
                    className="w-full accent-brand-500"
                  />
                </label>
                <label className="block text-sm font-medium space-y-1">
                  <span className="flex justify-between">
                    <span>Volumen de la pista</span>
                    <span className="text-brand-600 dark:text-brand-400">
                      {Math.round(volPista * 100)} %
                    </span>
                  </span>
                  <input
                    type="range"
                    min={0}
                    max={2}
                    step={0.05}
                    value={volPista}
                    onChange={(e) => setVolPista(Number(e.target.value))}
                    className="w-full accent-brand-500"
                  />
                </label>
              </div>
              <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 px-3 py-2">
                <summary className="cursor-pointer text-xs font-medium text-zinc-600 dark:text-zinc-300">
                  Ajuste fino de sincronización (desfase del micrófono)
                </summary>
                <div className="mt-2">
                  <Campo
                    etiqueta="Desfase (ms)"
                    name="desfase"
                    type="number"
                    defaultValue="0"
                    ayuda="Usa valores positivos o negativos si tu voz quedó ligeramente adelantada o atrasada."
                  />
                </div>
              </details>
            </Formulario>
          </Panel>
        </div>
      )}

      <ProcesoPanel
        key={proceso}
        proyectoId={id}
        seleccion={proceso}
        titulo="Producciones de karaoke y pistas"
        subtitulo="Reproduce tu vídeo karaoke, escucha las pistas separadas o descarga la mezcla final."
        tipos={["AUDIO_SEPARATION", "GENERATE_KARAOKE", "GENERATE_FINAL_MIX"]}
        revision={(p) => <RevisionLetra key={p.id} proyectoId={id} proceso={p} />}
      />
    </section>
  );
}
