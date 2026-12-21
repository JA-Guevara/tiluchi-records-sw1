import { useEffect, useState } from "react";
import { useParams, Link } from "react-router";
import { ActivoSelector } from "@/features/archivos";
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
const PASOS_KARAOKE = ["Canción", "Letra y guía", "Estilo y vista previa", "Confirmar"] as const;

export function PaginaKaraoke() {
  const id = useParams().proyectoId ?? "";
  const claveBorrador = `tiluchi-karaoke-letra-${id}`;
  const [proceso, setProceso] = useState("");
  const [paso, setPaso] = useState(0);
  const [audioId, setAudioId] = useState("");
  const [calidad, setCalidad] = useState<"alta" | "rapida">("alta");
  const [idioma, setIdioma] = useState("es");
  const [pausarRevision, setPausarRevision] = useState(true);
  const [vozGuia, setVozGuia] = useState(0);
  const [letraManual, setLetraManual] = useState(() => sessionStorage.getItem(claveBorrador) ?? "");
  const [plantillaId, setPlantillaId] = useState("clasico");
  const [estilo, setEstilo] = useState<EstiloKaraokeModelo>(
    () => obtenerPlantilla("clasico").estilo,
  );
  const [errorWizard, setErrorWizard] = useState("");

  const separar = useSeparar(id);
  const karaoke = useKaraoke(id);
  const mezcla = useMezcla(id);
  const toast = useToast();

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
        volumen_voz_guia: vozGuia,
        estilo,
      });
      setProceso(p.proceso_id);
      sessionStorage.removeItem(claveBorrador);
      toast.exito(
        "Karaoke enviado a la cola",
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
        descripcion="Separa pistas, diseña subtítulos con vista previa en vivo y graba tu interpretación."
        acciones={
          <Link to="../archivos" className="text-brand-600 hover:underline text-sm font-medium">
            Biblioteca de archivos →
          </Link>
        }
      />

      <div className="grid xl:grid-cols-12 gap-4 items-start">
        {/* Asistente guiado por pasos (KAR-01 + KAR-03) */}
        <Panel data-tour="crear-karaoke" className="xl:col-span-7 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-semibold text-lg">Nueva producción karaoke</h2>
              <p className="text-xs text-zinc-500">
                Sigue los pasos con valores recomendados listos para producir.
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
                etiqueta="Canción para karaoke"
                tipos={audioTipos}
                seleccion={audioId}
                cambiar={setAudioId}
              />
              <div className="space-y-2" role="radiogroup" aria-label="Calidad de separación">
                <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                  Calidad de la pista instrumental
                </p>
                <div className="grid sm:grid-cols-2 gap-3">
                  <TarjetaOpcion
                    titulo="Máxima calidad (más lento)"
                    descripcion="Separa la voz con mayor limpieza y menos eco."
                    detalle="Motor RoFormer"
                    seleccionada={calidad === "alta"}
                    alElegir={() => setCalidad("alta")}
                  />
                  <TarjetaOpcion
                    titulo="Rápido"
                    descripcion="Ideal para pruebas veloces o demos."
                    detalle="Motor Demucs"
                    seleccionada={calidad === "rapida"}
                    alElegir={() => setCalidad("rapida")}
                  />
                </div>
              </div>
              <Campo
                etiqueta="Idioma de la letra (opcional)"
                value={idioma}
                onChange={(e) => setIdioma(e.target.value)}
                placeholder="es"
                ayuda="Deja vacío para detección automática."
              />
            </div>
          )}

          {paso === 1 && (
            <div className="space-y-4 animate-aparecer">
              <label className="flex items-start gap-2.5 rounded-xl border border-zinc-200 dark:border-zinc-800 p-3 text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={pausarRevision}
                  onChange={(e) => setPausarRevision(e.target.checked)}
                  className="mt-1"
                />
                <span>
                  <strong>Revisar la letra antes de generar el video</strong>
                  <span className="block text-xs text-zinc-500">
                    Recomendado: te avisamos para corregir cualquier palabra antes de renderizar.
                  </span>
                </span>
              </label>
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
                  0 % deja solo la pista instrumental; 15–25 % mantiene una voz suave de referencia.
                </span>
              </label>
              <label className="block space-y-1.5 text-sm font-medium">
                <span>Pegar letra correcta (opcional)</span>
                <textarea
                  value={letraManual}
                  onChange={(e) => setLetraManual(e.target.value)}
                  rows={4}
                  placeholder="Si ya tienes la letra exacta, pégala aquí para alinearla con el audio (se guarda un borrador automático)."
                  className="w-full rounded-xl border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3.5 py-2.5 text-sm"
                />
              </label>
            </div>
          )}

          {paso === 2 && (
            <div className="space-y-4 animate-aparecer">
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
                        tipos={["PROJECT_COVER_IMAGE", "STORYBOARD_SCENE_IMAGE", "ORIGINAL_VIDEO"]}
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
                  <strong>Calidad:</strong>{" "}
                  {calidad === "alta" ? "Máxima calidad (más lento)" : "Rápido"}
                </p>
                <p>
                  <strong>Revisión de letra:</strong>{" "}
                  {pausarRevision ? "Sí, pausar antes del video" : "Automática sin pausa"}
                </p>
                <p>
                  <strong>Voz guía:</strong> {Math.round(vozGuia * 100)} % ·{" "}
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

          <div className="flex flex-wrap justify-between gap-2 pt-2 border-t border-zinc-200 dark:border-zinc-800">
            <Boton
              variante="secundario"
              disabled={paso === 0}
              onClick={() => setPaso((s) => Math.max(0, s - 1))}
            >
              Anterior
            </Boton>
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
                Generar karaoke (≈ 3 min de GPU)
              </Boton>
            )}
          </div>
        </Panel>

        {/* Columna lateral: separación rápida + grabadora */}
        <div className="xl:col-span-5 space-y-4">
          <Panel data-tour="separar">
            <h2 className="font-semibold mb-3">Separar voz e instrumental</h2>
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
                <option value="alta">Máxima calidad (más lento)</option>
                <option value="rapida">Rápido</option>
              </Selector>
            </Formulario>
          </Panel>

          <Grabadora proyectoId={id} />

          <Panel>
            <h2 className="font-semibold mb-3">Mezcla final</h2>
            <Formulario
              texto="Generar mezcla"
              enviar={async (d) => {
                const p = await mezcla.mutateAsync({
                  instrumental_activo_id: valor(d, "instrumental"),
                  toma_activo_id: valor(d, "toma"),
                  volumen_voz: numero(d, "voz"),
                  volumen_pista: numero(d, "pista"),
                  desfase_ms: numero(d, "desfase"),
                });
                setProceso(p.proceso_id);
                toast.exito("Mezcla encolada");
              }}
            >
              <ActivoSelector
                proyectoId={id}
                nombre="instrumental"
                etiqueta="Instrumental"
                tipos={["INSTRUMENTAL_STEM"]}
              />
              <ActivoSelector
                proyectoId={id}
                nombre="toma"
                etiqueta="Toma grabada"
                tipos={["RECORDED_TAKE"]}
              />
              <div className="grid grid-cols-3 gap-2">
                <Campo
                  etiqueta="Voz"
                  name="voz"
                  type="number"
                  min="0"
                  max="2"
                  step=".05"
                  defaultValue="1"
                />
                <Campo
                  etiqueta="Pista"
                  name="pista"
                  type="number"
                  min="0"
                  max="2"
                  step=".05"
                  defaultValue=".85"
                />
                <Campo etiqueta="Desfase (ms)" name="desfase" type="number" defaultValue="0" />
              </div>
            </Formulario>
          </Panel>
        </div>
      </div>

      <ProcesoPanel
        key={proceso}
        proyectoId={id}
        seleccion={proceso}
        tipos={["AUDIO_SEPARATION", "GENERATE_KARAOKE", "GENERATE_FINAL_MIX"]}
        revision={(p) => <RevisionLetra key={p.id} proyectoId={id} proceso={p} />}
      />
    </section>
  );
}
