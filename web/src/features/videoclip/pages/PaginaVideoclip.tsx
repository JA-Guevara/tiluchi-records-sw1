import { useEffect, useState } from "react";
import { useParams, Link, useLocation } from "react-router";
import { Activity, Film } from "lucide-react";
import { distribuirEscenas, type IdeaEscena } from "../model/escenas";
import { ESTILOS_VIDEOCLIP, FORMATOS_VIDEOCLIP, MOVIMIENTOS_VIDEOCLIP } from "../model/estilos";
import { ActivoSelector, useArchivos } from "@/features/archivos";
import { ProcesoPanel, useProcesos } from "@/features/procesos";
import { mensajeParaUsuario } from "@/shared/api/errores";
import {
  Aviso,
  Boton,
  Encabezado,
  Formulario,
  Insignia,
  Panel,
  Pasos,
  Selector,
  TarjetaOpcion,
  useToast,
  valor,
} from "@/shared/ui";
import { useAnalizarAudio, useVideoclip } from "../api/videoclip";
import { RevisionGuion } from "../components/RevisionGuion";

const PASOS_VIDEOCLIP = ["Canción e idea", "Estilo y encuadre", "Confirmar y producir"] as const;
const IDEAS_RAPIDAS = [
  "Un recorrido nocturno por la ciudad bajo luces neón que explotan de color en el estribillo.",
  "Atardecer dorado en un paisaje natural con planos suaves y atmósfera íntima acústica.",
  "Escenario de concierto futurista con siluetas, humo iluminado y cortes al ritmo de la música.",
] as const;

export function PaginaVideoclip() {
  const id = useParams().proyectoId ?? "";
  const claveBorrador = `tiluchi-videoclip-idea-${id}`;
  const ub = useLocation();
  const ideas = Array.isArray(ub.state?.ideas) ? (ub.state.ideas as IdeaEscena[]) : [];

  const [pestana, setPestana] = useState<"producir" | "analizar">("producir");
  const [p, setP] = useState("");
  const [paso, setPaso] = useState(0);
  const [audioId, setAudioId] = useState("");
  const [idea, setIdea] = useState(
    () =>
      (ideas.length > 0
        ? ideas
            .map((e) => e.titulo + ": " + e.descripcion)
            .join(". ")
            .slice(0, 1200)
        : sessionStorage.getItem(claveBorrador)) ?? "",
  );
  const [usarIdeas, setUsarIdeas] = useState(ideas.length > 0);
  const [estilo, setEstilo] = useState("cinematografico");
  const [formato, setFormato] = useState<"16:9" | "9:16" | "1:1">("16:9");
  const [movimiento, setMovimiento] = useState<"zoom" | "paneo" | "svd">("zoom");
  const [revisarGuion, setRevisarGuion] = useState(false);
  const [revisarImagenes, setRevisarImagenes] = useState(false);
  const [conservarEscenas, setConservarEscenas] = useState(false);
  const [karaokeId, setKaraokeId] = useState("");
  const [errorWizard, setErrorWizard] = useState("");

  const analizar = useAnalizarAudio(id);
  const producir = useVideoclip(id);
  const lista = useProcesos(id);
  const archivos = useArchivos(id);
  const toast = useToast();

  // UI-06: borrador automático de la idea del videoclip.
  useEffect(() => {
    if (idea.trim()) sessionStorage.setItem(claveBorrador, idea);
    else sessionStorage.removeItem(claveBorrador);
  }, [claveBorrador, idea]);

  async function lanzarVideoclip() {
    if (!audioId || idea.trim().length < 3) {
      setErrorWizard("Elige un audio y describe tu idea visual en el paso 1.");
      setPaso(0);
      return;
    }
    setErrorWizard("");
    try {
      const escenas = usarIdeas
        ? distribuirEscenas(
            ideas,
            archivos.data?.find((a) => a.id === audioId)?.duracion_segundos ?? 0,
          )
        : null;
      if (usarIdeas && !escenas) {
        throw new Error("No se pudo medir la duración real del audio; elige otro archivo.");
      }
      const res = await producir.mutateAsync({
        escenas_iniciales: escenas,
        audio_activo_id: audioId,
        prompt_idea: idea.trim(),
        estilo_visual: estilo,
        formato,
        movimiento_defecto: movimiento,
        pausar_revision_guion: revisarGuion,
        pausar_revision_imagenes: revisarImagenes,
        conservar_escenas: conservarEscenas,
        incluir_subtitulos: Boolean(karaokeId),
        karaoke_proceso_id: karaokeId || null,
      });
      setP(res.proceso_id);
      sessionStorage.removeItem(claveBorrador);
      toast.exito(
        "Videoclip enviado a la cola",
        revisarGuion ? "Te avisaremos cuando el guion esté listo para revisar." : undefined,
      );
    } catch (e) {
      const msg = mensajeParaUsuario(e);
      setErrorWizard(msg);
      toast.error("No se pudo iniciar el videoclip", msg);
    }
  }

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Estudio de videoclip"
        descripcion="Convierte tu canción en un guion visual por escenas, imágenes y montaje final."
        acciones={
          <Link to="../archivos" className="text-brand-600 hover:underline text-sm font-medium">
            Importar audio →
          </Link>
        }
      />

      <div
        role="tablist"
        aria-label="Herramientas de videoclip"
        className="flex flex-wrap gap-2 border-b border-zinc-200 dark:border-zinc-800 pb-3"
      >
        {(
          [
            ["producir", "Crear videoclip", Film],
            ["analizar", "Analizar canción", Activity],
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

      {pestana === "producir" && (
        <Panel data-tour="producir-video" className="space-y-5 animate-aparecer">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-semibold text-lg">Nueva producción</h2>
              <p className="text-xs text-zinc-500">
                Elige tu canción, define el estilo y produce automáticamente de principio a fin.
              </p>
            </div>
            <Insignia tono="marca">Paso {paso + 1} de 3</Insignia>
          </div>

          <Pasos pasos={PASOS_VIDEOCLIP} actual={paso} alCambiar={setPaso} />

          {paso === 0 && (
            <div className="space-y-4 animate-aparecer">
              <ActivoSelector
                proyectoId={id}
                nombre="audio_videoclip"
                etiqueta="Canción del videoclip"
                tipos={["ORIGINAL_AUDIO", "FINAL_MIX"]}
                seleccion={audioId}
                cambiar={setAudioId}
              />
              <div className="space-y-2">
                <label className="block space-y-1.5 text-sm font-medium">
                  <span>Describe la idea visual</span>
                  <textarea
                    value={idea}
                    onChange={(e) => setIdea(e.target.value)}
                    rows={4}
                    placeholder="Ej.: Un recorrido nocturno bajo luces cálidas, empezando íntimo y estallando en colores en el estribillo."
                    className="w-full rounded-xl border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3.5 py-2.5 text-sm"
                  />
                </label>
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-xs text-zinc-500">Ejemplos rápidos:</span>
                  {IDEAS_RAPIDAS.map((ej, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setIdea(ej)}
                      className="rounded-full border border-zinc-300 dark:border-zinc-700 px-2.5 py-1 text-xs text-zinc-600 dark:text-zinc-300 hover:border-brand-500 hover:text-brand-600 dark:hover:text-brand-400 transition"
                    >
                      Idea {idx + 1}
                    </button>
                  ))}
                </div>
              </div>
              {ideas.length > 0 && (
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={usarIdeas}
                    onChange={(e) => setUsarIdeas(e.target.checked)}
                  />
                  Usar las {ideas.length} escenas propuestas por el asistente
                </label>
              )}
            </div>
          )}

          {paso === 1 && (
            <div className="space-y-5 animate-aparecer">
              <div className="space-y-2">
                <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                  Estilo visual
                </p>
                <div
                  className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5"
                  role="radiogroup"
                  aria-label="Estilo visual"
                >
                  {ESTILOS_VIDEOCLIP.map((st) => {
                    const activo = estilo === st.id;
                    return (
                      <button
                        key={st.id}
                        type="button"
                        role="radio"
                        aria-checked={activo}
                        onClick={() => setEstilo(st.id)}
                        className={
                          "text-left rounded-2xl border overflow-hidden transition " +
                          (activo
                            ? "border-brand-500 ring-2 ring-brand-500/30"
                            : "border-zinc-200 dark:border-zinc-800 hover:border-brand-400")
                        }
                      >
                        <div className="h-12 w-full" style={{ background: st.gradiente }} />
                        <div className="p-2.5 bg-white dark:bg-zinc-900">
                          <p className="text-xs font-semibold">{st.nombre}</p>
                          <p className="text-[11px] text-zinc-500 line-clamp-2">{st.descripcion}</p>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                  Formato y encuadre
                </p>
                <div className="grid sm:grid-cols-3 gap-2.5" role="radiogroup" aria-label="Formato">
                  {FORMATOS_VIDEOCLIP.map((f) => {
                    const activo = formato === f.id;
                    return (
                      <button
                        key={f.id}
                        type="button"
                        role="radio"
                        aria-checked={activo}
                        onClick={() => setFormato(f.id)}
                        className={
                          "flex items-center gap-3 rounded-2xl border p-3 text-left transition " +
                          (activo
                            ? "border-brand-500 bg-brand-50/70 dark:bg-brand-500/10 ring-2 ring-brand-500/30"
                            : "border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 hover:border-brand-400")
                        }
                      >
                        <span
                          aria-hidden="true"
                          className="shrink-0 rounded border-2 border-brand-500 bg-brand-500/15"
                          style={{ width: f.w, height: f.h }}
                        />
                        <div>
                          <p className="text-xs font-semibold">{f.nombre}</p>
                          <p className="text-[11px] text-zinc-500">{f.uso}</p>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                  Movimiento de escenas
                </p>
                <div
                  className="grid sm:grid-cols-3 gap-2.5"
                  role="radiogroup"
                  aria-label="Movimiento"
                >
                  {MOVIMIENTOS_VIDEOCLIP.map((m) => (
                    <TarjetaOpcion
                      key={m.id}
                      titulo={m.titulo}
                      descripcion={m.descripcion}
                      seleccionada={movimiento === m.id}
                      alElegir={() => setMovimiento(m.id)}
                    />
                  ))}
                </div>
              </div>

              <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 p-3 space-y-2">
                <summary className="cursor-pointer text-sm font-medium">
                  Más opciones (pausas de revisión, escenas y subtítulos)
                </summary>
                <div className="pt-2 space-y-2">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={conservarEscenas}
                      onChange={(e) => setConservarEscenas(e.target.checked)}
                    />
                    Conservar imágenes y clips de escenas por separado en la biblioteca
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={revisarGuion}
                      onChange={(e) => setRevisarGuion(e.target.checked)}
                    />
                    Opcional: pausar para revisar y editar el guion antes de generar imágenes
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={revisarImagenes}
                      onChange={(e) => setRevisarImagenes(e.target.checked)}
                    />
                    Opcional: pausar para revisar y regenerar imágenes antes del montaje
                  </label>
                  <Selector
                    etiqueta="Subtítulos desde karaoke (opcional)"
                    value={karaokeId}
                    onChange={(e) => setKaraokeId(e.target.value)}
                  >
                    <option value="">Sin subtítulos</option>
                    {lista.data
                      ?.filter((x) => x.tipo === "GENERATE_KARAOKE" && x.estado === "COMPLETED")
                      .map((x) => (
                        <option key={x.id} value={x.id}>
                          Karaoke del {new Date(x.creado_en).toLocaleString()}
                        </option>
                      ))}
                  </Selector>
                </div>
              </details>
            </div>
          )}

          {paso === 2 && (
            <div className="space-y-4 animate-aparecer">
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950/60 p-4 text-sm space-y-1.5">
                <p>
                  <strong>Estilo:</strong>{" "}
                  {ESTILOS_VIDEOCLIP.find((e) => e.id === estilo)?.nombre ?? estilo} ·{" "}
                  <strong>Formato:</strong> {formato} · <strong>Movimiento:</strong>{" "}
                  {MOVIMIENTOS_VIDEOCLIP.find((m) => m.id === movimiento)?.titulo ?? movimiento}
                </p>
                <p>
                  <strong>Revisiones activas:</strong>{" "}
                  {[revisarGuion && "Guion", revisarImagenes && "Imágenes"]
                    .filter(Boolean)
                    .join(" + ") || "Ninguna (automático)"}{" "}
                  · <strong>Entrega:</strong>{" "}
                  {conservarEscenas ? "Videoclip + escenas separadas" : "Solo videoclip final"}
                </p>
                <p className="text-xs text-zinc-600 dark:text-zinc-400">
                  <strong>Idea:</strong> {idea.trim() || "Sin descripción todavía"}
                </p>
              </div>
              {(!audioId || idea.trim().length < 3) && (
                <p className="text-xs text-amber-600 dark:text-amber-400">
                  Falta:{" "}
                  {!audioId
                    ? "seleccionar la canción en el paso 1."
                    : "escribir una idea visual de al menos 3 caracteres."}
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
            {paso < PASOS_VIDEOCLIP.length - 1 ? (
              <Boton onClick={() => setPaso((s) => Math.min(PASOS_VIDEOCLIP.length - 1, s + 1))}>
                Siguiente
              </Boton>
            ) : (
              <Boton
                cargando={producir.isPending}
                disabled={!audioId || idea.trim().length < 3}
                onClick={() => void lanzarVideoclip()}
              >
                Producir videoclip
              </Boton>
            )}
          </div>
        </Panel>
      )}

      {pestana === "analizar" && (
        <Panel data-tour="analizar-audio" className="max-w-2xl space-y-3 animate-aparecer">
          <div>
            <h2 className="font-semibold text-lg">Analizar canción (ritmo y secciones)</h2>
            <p className="text-xs text-zinc-500">
              Mide duración, BPM y energía en segundos directamente en el servidor sin usar GPU.
            </p>
          </div>
          <Formulario
            texto="Analizar audio"
            enviar={async (d) => {
              const res = await analizar.mutateAsync({ audio_activo_id: valor(d, "audio") });
              setP(res.proceso_id);
              toast.exito("Análisis iniciado");
            }}
          >
            <ActivoSelector
              proyectoId={id}
              nombre="audio"
              etiqueta="Audio original"
              tipos={["ORIGINAL_AUDIO", "FINAL_MIX"]}
            />
          </Formulario>
        </Panel>
      )}

      <ProcesoPanel
        key={p}
        proyectoId={id}
        seleccion={p}
        titulo="Producciones de videoclip"
        subtitulo="Reproduce el videoclip final, explora las escenas generadas o revisa el avance en vivo."
        tipos={[
          "ANALYZE_AUDIO",
          "PRODUCE_VIDEOCLIP",
          "GENERATE_STORYBOARD",
          "GENERATE_VIDEO_CLIPS",
          "COMPOSE_VIDEOCLIP",
        ]}
        revision={(proc) => (
          <RevisionGuion
            key={proc.id + proc.estado + String(proc.estado_intermedio.etapa_revision)}
            proyectoId={id}
            proceso={proc}
          />
        )}
      />
    </section>
  );
}
