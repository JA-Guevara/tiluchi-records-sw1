import { useMemo, useState } from "react";
import { useParams, Link } from "react-router";
import { CheckCircle2, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { ActivoSelector, VistaActivo } from "@/features/archivos";
import { ProcesoPanel, useProceso, useProcesos } from "@/features/procesos";
import {
  useTextoConsentimiento,
  useConsentimientos,
  useRegistrarConsentimiento,
  useRevocar,
  useAnalizar,
  useVistaPrevia,
  useReemplazo,
} from "../api/reemplazo";
import {
  Panel,
  Encabezado,
  Formulario,
  Campo,
  Boton,
  Aviso,
  ResultadoConsulta,
  DialogoConfirmacion,
  Insignia,
  Pasos,
  TarjetaOpcion,
  useToast,
  valor,
  numero,
} from "@/shared/ui";
import { ComparadorAntesDespues } from "../components/ComparadorAntesDespues";
import { mensajeParaUsuario } from "@/shared/api/errores";

const videos = ["ORIGINAL_VIDEO", "FACE_SWAP_SOURCE_VIDEO", "KARAOKE_PERFORMANCE_VIDEO"];
const fotos = ["FACE_SWAP_SOURCE_IMAGE", "PROJECT_COVER_IMAGE"];

export function PaginaReemplazoFacial() {
  const id = useParams().proyectoId ?? "";
  const texto = useTextoConsentimiento();
  const consent = useConsentimientos(id);
  const registrar = useRegistrarConsentimiento(id);
  const revocar = useRevocar(id);
  const analizar = useAnalizar(id);
  const vista = useVistaPrevia(id);
  const reemplazo = useReemplazo(id);
  const toast = useToast();
  const [proceso, setProceso] = useState("");
  const [cantidad, setCantidad] = useState(1);
  const [modo, setModo] = useState<"vista" | "final">("vista");
  const [videoDestino, setVideoDestino] = useState("");
  const [seleccionManual, setSeleccionManual] = useState<{
    frame: number;
    pos: number;
    numero: number | null;
  } | null>(null);
  const [calidad, setCalidad] = useState<"rapida" | "alta">("rapida");
  const [modoSelector, setModoSelector] = useState<"reference" | "one" | "many">("reference");
  const [distancia, setDistancia] = useState(0.6);
  const [error, setError] = useState("");
  const [porRevocar, setPorRevocar] = useState<string | null>(null);

  const procesosProyecto = useProcesos(id);
  const analisisCompletadoId = useMemo(() => {
    const lista = procesosProyecto.data ?? [];
    if (proceso) {
      const actual = lista.find(
        (p) => p.id === proceso && p.tipo === "ANALYZE_VIDEO_FACES" && p.estado === "COMPLETED",
      );
      if (actual) return actual.id;
    }
    const completados = lista
      .filter((p) => p.tipo === "ANALYZE_VIDEO_FACES" && p.estado === "COMPLETED")
      .sort((a, b) => new Date(b.creado_en).getTime() - new Date(a.creado_en).getTime());
    return completados[0]?.id;
  }, [procesosProyecto.data, proceso]);
  const analisisDetalle = useProceso(analisisCompletadoId);
  const rostrosDetectados = useMemo(() => {
    const res = analisisDetalle.data?.resultado as
      | {
          video_activo_id?: string;
          rostros?: Array<{
            miniatura_activo_id?: string;
            segundo: number;
            frame_referencia: number;
            posicion_rostro: number;
          }>;
        }
      | undefined;
    if (!res?.rostros?.length) return [];
    if (videoDestino && res.video_activo_id && res.video_activo_id !== videoDestino) return [];
    return res.rostros;
  }, [analisisDetalle.data, videoDestino]);

  const rostroActivo = useMemo(() => {
    if (seleccionManual) return seleccionManual;
    if (rostrosDetectados.length > 0) {
      return {
        frame: rostrosDetectados[0].frame_referencia,
        pos: rostrosDetectados[0].posicion_rostro,
        numero: 1,
      };
    }
    return { frame: 0, pos: 0, numero: null };
  }, [seleccionManual, rostrosDetectados]);
  const frame = rostroActivo.frame;
  const pos = rostroActivo.pos;
  const rostroElegido = rostroActivo.numero;

  const vigentes = consent.data?.filter((c) => c.vigente) ?? [];
  const consentimientoActivo = vigentes[0];
  const pasoVisual = !vigentes.length ? 0 : !videoDestino ? 1 : 2;

  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Reemplazo facial"
        descripcion="Sigue 3 pasos sencillos: autoriza el consentimiento, elige el rostro y prueba una vista previa antes de generar el vídeo."
        acciones={
          <Link to="../archivos" className="text-brand-600 hover:underline text-sm font-medium">
            Importar vídeo y fotos →
          </Link>
        }
      />

      <Pasos
        pasos={["1. Consentimiento", "2. Detectar rostros", "3. Foto y resultado"]}
        actual={pasoVisual}
      />

      <Panel data-tour="consentimiento" className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck
              size={18}
              className="text-brand-600 dark:text-brand-400"
              aria-hidden="true"
            />
            <h2 className="font-semibold">Consentimiento obligatorio</h2>
          </div>
          <Insignia tono={vigentes.length > 0 ? "exito" : "aviso"}>
            {vigentes.length > 0 ? "Activo y verificado" : "Requerido para continuar"}
          </Insignia>
        </div>

        <ResultadoConsulta
          pendiente={texto.isPending || consent.isPending}
          error={texto.error || consent.error}
        >
          {vigentes.length > 0 ? (
            <div className="space-y-3">
              {vigentes.map((c) => (
                <div
                  key={c.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2.5"
                >
                  <div className="flex items-center gap-2 text-sm">
                    <CheckCircle2 size={16} className="text-emerald-600 dark:text-emerald-400" />
                    <span>
                      Consentimiento vigente registrado el{" "}
                      <strong>
                        {c.creado_en ? new Date(c.creado_en).toLocaleDateString() : "hoy"}
                      </strong>
                      . Se selecciona automáticamente al procesar.
                    </span>
                  </div>
                  <Boton
                    variante="peligro"
                    className="text-xs px-3 py-1.5"
                    onClick={() => setPorRevocar(c.id)}
                  >
                    Revocar
                  </Boton>
                </div>
              ))}
              {texto.data && (
                <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 px-3 py-2 text-xs">
                  <summary className="cursor-pointer font-medium text-zinc-600 dark:text-zinc-300">
                    Ver texto oficial del consentimiento
                  </summary>
                  <p className="mt-2 whitespace-pre-wrap text-zinc-600 dark:text-zinc-400">
                    {texto.data.texto_oficial}
                  </p>
                </details>
              )}
            </div>
          ) : (
            texto.data && (
              <Formulario
                texto="Aceptar y registrar consentimiento"
                enviar={async () => {
                  await registrar.mutateAsync(texto.data!.texto_oficial);
                  toast.exito(
                    "Consentimiento registrado",
                    "Ya puedes detectar y reemplazar rostros.",
                  );
                }}
              >
                <p className="rounded-xl bg-zinc-50 dark:bg-zinc-950/60 border border-zinc-200 dark:border-zinc-800 p-3 text-sm whitespace-pre-wrap">
                  {texto.data.texto_oficial}
                </p>
                <label className="flex items-start gap-2 text-sm cursor-pointer">
                  <input type="checkbox" required className="mt-1" />
                  <span>
                    Confirmo contar con la autorización expresa de las personas involucradas.
                  </span>
                </label>
              </Formulario>
            )
          )}
        </ResultadoConsulta>
        {error && <Aviso tono="error">{error}</Aviso>}
      </Panel>

      <div className="grid xl:grid-cols-12 gap-4 items-start">
        <Panel data-tour="rostros" className="xl:col-span-5 space-y-3">
          <div>
            <h2 className="font-semibold">Paso 2 · Detectar rostros del vídeo</h2>
            <p className="text-xs text-zinc-500">
              Opcional pero recomendado: saca miniaturas de cada rostro para elegir con un clic.
            </p>
          </div>
          <Formulario
            texto="Analizar vídeo"
            enviar={async (d) => {
              const vid = videoDestino || valor(d, "video");
              if (!videoDestino && vid) setVideoDestino(vid);
              const p = await analizar.mutateAsync({
                video_activo_id: vid,
                intervalo_segundos: numero(d, "intervalo") || 2,
                max_rostros: numero(d, "max") || 12,
              });
              setSeleccionManual(null);
              setProceso(p.proceso_id);
              toast.exito("Análisis de rostros encolado");
            }}
          >
            <ActivoSelector
              proyectoId={id}
              nombre="video"
              seleccion={videoDestino}
              cambiar={(v) => {
                setVideoDestino(v);
                setSeleccionManual(null);
              }}
              etiqueta="Vídeo"
              tipos={videos}
            />
            <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 px-3 py-2">
              <summary className="cursor-pointer text-xs font-medium text-zinc-600 dark:text-zinc-300 flex items-center gap-1.5">
                <SlidersHorizontal size={13} aria-hidden="true" /> Opciones avanzadas de detección
              </summary>
              <div className="grid grid-cols-2 gap-2.5 mt-3">
                <Campo
                  etiqueta="Intervalo (s)"
                  name="intervalo"
                  type="number"
                  min=".5"
                  max="10"
                  step=".5"
                  defaultValue="2"
                />
                <Campo
                  etiqueta="Máximo de rostros"
                  name="max"
                  type="number"
                  min="1"
                  max="12"
                  defaultValue="12"
                />
              </div>
            </details>
          </Formulario>
        </Panel>

        <Panel data-tour="reemplazo" className="xl:col-span-7 space-y-4">
          <div>
            <h2 className="font-semibold">Paso 3 · Elegir foto nueva y generar</h2>
            <p className="text-xs text-zinc-500">
              Te recomendamos generar primero una vista previa de un fotograma antes del vídeo
              completo.
            </p>
          </div>

          {!consentimientoActivo && (
            <Aviso>
              Acepta primero el consentimiento obligatorio arriba para habilitar este paso.
            </Aviso>
          )}

          <Formulario
            deshabilitado={!consentimientoActivo}
            texto={
              modo === "vista" ? "Generar vista previa (1 fotograma)" : "Generar vídeo completo"
            }
            enviar={async (d) => {
              const consentId = consentimientoActivo?.id ?? "";
              const base = {
                video_activo_id: videoDestino || valor(d, "video"),
                consentimiento_id: consentId,
                calidad,
                modo_selector: modoSelector,
                distancia_rostro: distancia,
                frame_referencia: frame,
                posicion_rostro: pos,
                foto_activo_id: valor(d, "foto0"),
              };
              if (modo === "vista") {
                const p = await vista.mutateAsync(base);
                setProceso(p.proceso_id);
                toast.exito("Vista previa encolada");
              } else {
                const pares = Array.from({ length: cantidad }, (_, i) => ({
                  foto_activo_id: valor(d, "foto" + i),
                  frame_referencia: i === 0 ? frame : numero(d, "frame" + i),
                  posicion_rostro: i === 0 ? pos : numero(d, "pos" + i),
                }));
                const p = await reemplazo.mutateAsync({
                  ...base,
                  pares: cantidad > 1 ? pares : undefined,
                });
                setProceso(p.proceso_id);
                toast.exito("Reemplazo facial encolado");
              }
            }}
          >
            <ActivoSelector
              proyectoId={id}
              nombre="video"
              seleccion={videoDestino}
              cambiar={(v) => {
                setVideoDestino(v);
                setSeleccionManual(null);
              }}
              etiqueta="Vídeo de destino"
              tipos={videos}
            />

            {rostrosDetectados.length > 0 ? (
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-medium text-zinc-700 dark:text-zinc-300">
                    Rostros detectados en el vídeo ({rostrosDetectados.length})
                  </p>
                  {rostroElegido !== null && (
                    <Insignia tono="exito">
                      Rostro {rostroElegido} activo (frame {frame})
                    </Insignia>
                  )}
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {rostrosDetectados.map((r, i) => {
                    const activoCard = frame === r.frame_referencia && pos === r.posicion_rostro;
                    return (
                      <div
                        key={`${r.frame_referencia}-${r.posicion_rostro}-${i}`}
                        className={
                          "rounded-xl border p-2 transition space-y-2 " +
                          (activoCard
                            ? "border-brand-500 bg-brand-500/10 ring-1 ring-brand-500/40"
                            : "border-zinc-200 dark:border-zinc-800 hover:border-brand-500/50")
                        }
                      >
                        {r.miniatura_activo_id && (
                          <VistaActivo
                            id={r.miniatura_activo_id}
                            mime="image/png"
                            nombre={`Rostro ${i + 1}`}
                            abiertoPorDefecto
                            ocultarToggle
                          />
                        )}
                        <Boton
                          type="button"
                          variante={activoCard ? "primario" : "secundario"}
                          className="w-full py-1.5 text-xs"
                          onClick={() =>
                            setSeleccionManual({
                              frame: r.frame_referencia,
                              pos: r.posicion_rostro,
                              numero: i + 1,
                            })
                          }
                        >
                          {activoCard
                            ? `Rostro ${i + 1} · ${r.segundo}s ✓`
                            : `Usar rostro ${i + 1} (${r.segundo}s)`}
                        </Boton>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : videoDestino ? (
              <p className="text-xs text-zinc-500">
                Consejo: analiza el vídeo en el Paso 2 para elegir el rostro exacto y evitar
                fotogramas negros al inicio.
              </p>
            ) : null}

            <ActivoSelector
              proyectoId={id}
              nombre="foto0"
              etiqueta="Foto del nuevo rostro"
              tipos={fotos}
            />

            <div className="space-y-2" role="radiogroup" aria-label="Tipo de resultado">
              <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                ¿Qué deseas generar?
              </p>
              <div className="grid sm:grid-cols-2 gap-2.5">
                <TarjetaOpcion
                  titulo="Vista previa rápida"
                  descripcion="Compara antes y después en un solo fotograma."
                  seleccionada={modo === "vista"}
                  alElegir={() => setModo("vista")}
                />
                <TarjetaOpcion
                  titulo="Vídeo completo"
                  descripcion="Aplica el reemplazo a todo el vídeo con marca de IA."
                  seleccionada={modo === "final"}
                  alElegir={() => setModo("final")}
                />
              </div>
            </div>

            <div className="space-y-2" role="radiogroup" aria-label="Calidad del reemplazo">
              <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">Calidad</p>
              <div className="grid sm:grid-cols-2 gap-2.5">
                <TarjetaOpcion
                  titulo="Rápido (recomendado)"
                  descripcion="Ideal para vistas previas y pruebas ágiles."
                  seleccionada={calidad === "rapida"}
                  alElegir={() => setCalidad("rapida")}
                />
                <TarjetaOpcion
                  titulo="Máxima calidad (más lento)"
                  descripcion="Mayor fidelidad facial para el resultado final."
                  seleccionada={calidad === "alta"}
                  alElegir={() => setCalidad("alta")}
                />
              </div>
            </div>

            <div className="space-y-2" role="radiogroup" aria-label="A quién reemplazar">
              <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
                ¿A quién reemplazar en el vídeo?
              </p>
              <div className="grid sm:grid-cols-3 gap-2">
                <TarjetaOpcion
                  titulo="Solo el elegido"
                  descripcion="Mantiene la misma persona en todo el vídeo."
                  seleccionada={modoSelector === "reference"}
                  alElegir={() => setModoSelector("reference")}
                />
                <TarjetaOpcion
                  titulo="Persona principal"
                  descripcion="Cambia el rostro más visible en cada toma."
                  seleccionada={modoSelector === "one"}
                  alElegir={() => setModoSelector("one")}
                />
                <TarjetaOpcion
                  titulo="Todos los rostros"
                  descripcion="Aplica el rostro nuevo a todos en pantalla."
                  seleccionada={modoSelector === "many"}
                  alElegir={() => setModoSelector("many")}
                />
              </div>
            </div>

            <details className="rounded-xl border border-zinc-200 dark:border-zinc-800 px-3 py-2 space-y-3">
              <summary className="cursor-pointer text-xs font-medium text-zinc-600 dark:text-zinc-300 flex items-center gap-1.5">
                <SlidersHorizontal size={13} aria-hidden="true" /> Opciones avanzadas (tolerancia,
                varios rostros o fotograma manual)
              </summary>
              <div className="space-y-3 pt-2">
                <div className="space-y-1">
                  <label
                    htmlFor="distancia-rostro-range"
                    className="flex items-center justify-between text-xs font-medium text-zinc-700 dark:text-zinc-300"
                  >
                    <span>Tolerancia de coincidencia facial</span>
                    <span className="font-mono text-brand-500">{distancia.toFixed(2)}</span>
                  </label>
                  <input
                    id="distancia-rostro-range"
                    type="range"
                    min="0.3"
                    max="1.0"
                    step="0.05"
                    value={distancia}
                    onChange={(e) => setDistancia(Number(e.target.value))}
                    className="w-full accent-brand-500"
                  />
                  <p className="text-[11px] text-zinc-500">
                    Más alto ayuda en videoclips con giros de cabeza o luces de escenario
                    (recomendado: 0.60).
                  </p>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <Campo
                    etiqueta="Fotograma de referencia"
                    type="number"
                    min="0"
                    step="1"
                    value={frame}
                    onChange={(e) =>
                      setSeleccionManual({
                        frame: Math.max(0, +e.target.value),
                        pos,
                        numero: null,
                      })
                    }
                  />
                  <Campo
                    etiqueta="Índice del rostro"
                    type="number"
                    min="0"
                    value={pos}
                    onChange={(e) =>
                      setSeleccionManual({
                        frame,
                        pos: Math.max(0, +e.target.value),
                        numero: null,
                      })
                    }
                  />
                </div>
                {modo === "final" && (
                  <>
                    <Campo
                      etiqueta="Cantidad de rostros distintos"
                      type="number"
                      min="1"
                      max="12"
                      value={cantidad}
                      onChange={(e) => setCantidad(Math.min(12, Math.max(1, +e.target.value)))}
                    />
                    {Array.from({ length: Math.max(0, cantidad - 1) }, (_, idx) => {
                      const i = idx + 1;
                      return (
                        <div key={i} className="border-t pt-2 space-y-2">
                          <ActivoSelector
                            proyectoId={id}
                            nombre={"foto" + i}
                            etiqueta={"Foto adicional " + (i + 1)}
                            tipos={fotos}
                          />
                          <div className="grid grid-cols-2 gap-2">
                            <Campo
                              etiqueta="Fotograma"
                              name={"frame" + i}
                              type="number"
                              min="0"
                              defaultValue="0"
                            />
                            <Campo
                              etiqueta="Índice rostro"
                              name={"pos" + i}
                              type="number"
                              min="0"
                              defaultValue={i}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </>
                )}
              </div>
            </details>
          </Formulario>
        </Panel>
      </div>

      <ProcesoPanel
        key={proceso}
        proyectoId={id}
        seleccion={proceso}
        titulo="Resultados de reemplazo facial"
        subtitulo="Visualiza la vista previa antes/después, elige rostros detectados y reproduce el vídeo final."
        ocultarResultadosEnTipos={["ANALYZE_VIDEO_FACES", "FACE_SWAP_PREVIEW"]}
        tipos={["ANALYZE_VIDEO_FACES", "FACE_SWAP_PREVIEW", "FACE_SWAP"]}
        revision={(p) => (
          <div className="space-y-4">
            {p.tipo === "FACE_SWAP_PREVIEW" &&
              typeof p.resultado?.vista_previa_activo_id === "string" &&
              (typeof p.resultado?.fotograma_original_activo_id === "string" ||
                typeof p.entrada?.foto_activo_id === "string") && (
                <div className="space-y-3">
                  <ComparadorAntesDespues
                    antesActivoId={String(
                      p.resultado.fotograma_original_activo_id ?? p.entrada?.foto_activo_id,
                    )}
                    despuesActivoId={String(p.resultado.vista_previa_activo_id)}
                  />
                  {consentimientoActivo &&
                    typeof p.entrada?.video_activo_id === "string" &&
                    typeof p.entrada?.foto_activo_id === "string" && (
                      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-brand-500/30 bg-brand-500/5 px-3 py-2.5">
                        <p className="text-xs text-zinc-600 dark:text-zinc-300">
                          ¿Se ve bien el cambio? Aplica exactamente esta misma configuración al
                          vídeo completo.
                        </p>
                        <Boton
                          type="button"
                          cargando={reemplazo.isPending}
                          onClick={async () => {
                            try {
                              const nuevo = await reemplazo.mutateAsync({
                                video_activo_id: String(p.entrada!.video_activo_id),
                                foto_activo_id: String(p.entrada!.foto_activo_id),
                                consentimiento_id: consentimientoActivo.id,
                                calidad: p.entrada?.calidad === "rapida" ? "rapida" : "alta",
                                frame_referencia: Number(p.entrada?.frame_referencia ?? 0),
                                posicion_rostro: Number(p.entrada?.posicion_rostro ?? 0),
                                modo_selector:
                                  p.entrada?.modo_selector === "one" ||
                                  p.entrada?.modo_selector === "many"
                                    ? p.entrada.modo_selector
                                    : "reference",
                                distancia_rostro: Number(p.entrada?.distancia_rostro ?? 0.6),
                              });
                              setProceso(nuevo.proceso_id);
                              toast.exito(
                                "Reemplazo de vídeo completo encolado",
                                "Te avisaremos apenas termine el procesamiento.",
                              );
                            } catch (e) {
                              setError(mensajeParaUsuario(e));
                            }
                          }}
                        >
                          Aplicar este rostro al vídeo completo
                        </Boton>
                      </div>
                    )}
                </div>
              )}
            <div className="grid md:grid-cols-3 gap-3">
              {Array.isArray(p.resultado?.rostros) &&
                p.resultado.rostros.map(
                  (
                    r: {
                      miniatura_activo_id?: string;
                      segundo: number;
                      frame_referencia: number;
                      posicion_rostro: number;
                    },
                    i,
                  ) => (
                    <Panel key={i} className="space-y-2">
                      <p className="text-sm font-medium">
                        Rostro {i + 1} · segundo {r.segundo}
                      </p>
                      {r.miniatura_activo_id && (
                        <VistaActivo
                          id={r.miniatura_activo_id}
                          mime="image/png"
                          nombre={"Rostro " + (i + 1)}
                          abiertoPorDefecto
                          ocultarToggle
                        />
                      )}
                      <Boton
                        className="w-full"
                        onClick={() => {
                          if (typeof p.resultado?.video_activo_id === "string")
                            setVideoDestino(p.resultado.video_activo_id);
                          setSeleccionManual({
                            frame: r.frame_referencia,
                            pos: r.posicion_rostro,
                            numero: i + 1,
                          });
                          toast.exito(
                            `Rostro ${i + 1} seleccionado`,
                            "Ahora elige la foto nueva en el paso 3.",
                          );
                        }}
                      >
                        Usar este rostro
                      </Boton>
                    </Panel>
                  ),
                )}
            </div>
          </div>
        )}
      />

      <DialogoConfirmacion
        abierto={Boolean(porRevocar)}
        titulo="Revocar consentimiento"
        mensaje="Al revocar este consentimiento se purgarán de forma permanente los archivos faciales asociados."
        detalles={[
          "Se borrarán fotos de rostro, miniaturas detectadas y videos resultantes vinculados.",
          "Quedará registro en la bitácora de privacidad.",
        ]}
        textoConfirmar="Sí, revocar y purgar"
        ocupado={revocar.isPending}
        alCancelar={() => setPorRevocar(null)}
        alConfirmar={async () => {
          if (!porRevocar) return;
          try {
            await revocar.mutateAsync(porRevocar);
            toast.exito("Consentimiento revocado", "Los archivos asociados fueron eliminados.");
          } catch (e) {
            setError(mensajeParaUsuario(e));
          } finally {
            setPorRevocar(null);
          }
        }}
      />
    </section>
  );
}
