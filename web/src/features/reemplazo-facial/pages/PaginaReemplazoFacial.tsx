import { useState } from "react";
import { useParams, Link } from "react-router";
import { ActivoSelector, VistaActivo } from "@/features/archivos";
import { ProcesoPanel } from "@/features/procesos";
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
  Selector,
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
  const [modo, setModo] = useState("vista");
  const [videoDestino, setVideoDestino] = useState("");
  const [frame, setFrame] = useState(0);
  const [pos, setPos] = useState(0);
  const [calidad, setCalidad] = useState<"rapida" | "alta">("rapida");
  const [error, setError] = useState("");
  const [porRevocar, setPorRevocar] = useState<string | null>(null);
  const vigentes = consent.data?.filter((c) => c.vigente) ?? [];
  const pasoVisual = !vigentes.length ? 0 : !videoDestino ? 1 : 2;
  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Reemplazo facial"
        descripcion="Analiza rostros, compara antes/después en un fotograma y genera el resultado con consentimiento auditable."
        acciones={
          <Link to="../archivos" className="text-brand-600 hover:underline text-sm font-medium">
            Importar vídeo y fotos →
          </Link>
        }
      />
      <Pasos
        pasos={["Consentimiento", "Detectar rostros", "Vista previa y resultado"]}
        actual={pasoVisual}
      />
      <Panel data-tour="consentimiento" className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold">Consentimiento obligatorio</h2>
          <Insignia tono={vigentes.length > 0 ? "exito" : "aviso"}>
            {vigentes.length > 0 ? `${vigentes.length} vigente(s)` : "Pendiente"}
          </Insignia>
        </div>
        <ResultadoConsulta
          pendiente={texto.isPending || consent.isPending}
          error={texto.error || consent.error}
        >
          {texto.data && (
            <Formulario
              texto="Registrar consentimiento"
              enviar={() => registrar.mutateAsync(texto.data!.texto_oficial)}
            >
              <p className="text-sm whitespace-pre-wrap">{texto.data.texto_oficial}</p>
              <label className="flex gap-2 text-sm">
                <input type="checkbox" required /> Confirmo tener los permisos de las personas
                involucradas.
              </label>
            </Formulario>
          )}
          {vigentes.map((c) => (
            <div className="flex gap-3 justify-between items-center border-t pt-2" key={c.id}>
              <span className="text-sm">
                Consentimiento vigente · {c.creado_en ? new Date(c.creado_en).toLocaleString() : ""}
              </span>
              <Boton variante="peligro" onClick={() => setPorRevocar(c.id)}>
                Revocar
              </Boton>
            </div>
          ))}
        </ResultadoConsulta>
        {error && <Aviso tono="error">{error}</Aviso>}
      </Panel>
      <div className="grid xl:grid-cols-2 gap-4">
        <Panel data-tour="rostros">
          <h2 className="font-semibold mb-3">Detectar rostros</h2>
          <Formulario
            texto="Analizar vídeo"
            enviar={async (d) => {
              const p = await analizar.mutateAsync({
                video_activo_id: valor(d, "video"),
                intervalo_segundos: numero(d, "intervalo"),
                max_rostros: numero(d, "max"),
              });
              setProceso(p.proceso_id);
            }}
          >
            <ActivoSelector proyectoId={id} nombre="video" etiqueta="Vídeo" tipos={videos} />
            <Campo
              etiqueta="Intervalo de análisis (s)"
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
          </Formulario>
        </Panel>
        <Panel data-tour="reemplazo">
          <h2 className="font-semibold mb-3">Configurar reemplazo</h2>
          {!vigentes.length && (
            <Aviso>Registra consentimiento para habilitar esta producción.</Aviso>
          )}
          <Formulario
            deshabilitado={!vigentes.length}
            texto="Crear vista previa o resultado"
            enviar={async (d) => {
              const base = {
                video_activo_id: valor(d, "video"),
                consentimiento_id: valor(d, "consent"),
                calidad: valor(d, "calidad") as "alta" | "rapida",
                frame_referencia: frame,
                posicion_rostro: pos,
                foto_activo_id: valor(d, "foto0"),
              };
              if (valor(d, "modo") === "vista") {
                const p = await vista.mutateAsync(base);
                setProceso(p.proceso_id);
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
              }
            }}
          >
            <ActivoSelector
              proyectoId={id}
              nombre="video"
              seleccion={videoDestino}
              cambiar={setVideoDestino}
              etiqueta="Vídeo de destino"
              tipos={videos}
            />
            <Selector etiqueta="Consentimiento" name="consent" required>
              {vigentes.map((c) => (
                <option value={c.id} key={c.id}>
                  {c.creado_en ?? c.id}
                </option>
              ))}
            </Selector>
            <Selector
              etiqueta="Modo"
              name="modo"
              value={modo}
              onChange={(e) => setModo(e.target.value)}
            >
              <option value="vista">Vista previa</option>
              <option value="final">Resultado completo</option>
            </Selector>
            <div className="space-y-2" role="radiogroup" aria-label="Calidad del reemplazo">
              <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">Calidad</p>
              <input type="hidden" name="calidad" value={calidad} />
              <div className="grid sm:grid-cols-2 gap-2.5">
                <TarjetaOpcion
                  titulo="Rápido (recomendado)"
                  descripcion="Ideal para pruebas y vistas previas ágiles."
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
            <Campo
              etiqueta="Cantidad de rostros (resultado completo)"
              type="number"
              min="1"
              max="12"
              value={modo === "vista" ? 1 : cantidad}
              disabled={modo === "vista"}
              onChange={(e) => setCantidad(Math.min(12, Math.max(1, +e.target.value)))}
            />
            {Array.from({ length: modo === "vista" ? 1 : cantidad }, (_, i) => (
              <div key={i} className="border-t pt-2 space-y-2">
                <ActivoSelector
                  proyectoId={id}
                  nombre={"foto" + i}
                  etiqueta={"Foto de reemplazo " + (i + 1)}
                  tipos={fotos}
                />
                {i === 0 ? (
                  <div className="grid grid-cols-2 gap-2">
                    <Campo
                      etiqueta="Fotograma del vídeo"
                      type="number"
                      min="0"
                      step="1"
                      value={frame}
                      onChange={(e) => setFrame(+e.target.value)}
                    />
                    <Campo
                      etiqueta="Posición del rostro"
                      type="number"
                      min="0"
                      value={pos}
                      onChange={(e) => setPos(+e.target.value)}
                    />
                  </div>
                ) : (
                  <div className="grid grid-cols-2 gap-2">
                    <Campo
                      etiqueta="Fotograma"
                      name={"frame" + i}
                      type="number"
                      min="0"
                      step="1"
                      defaultValue="0"
                    />
                    <Campo
                      etiqueta="Posición"
                      name={"pos" + i}
                      type="number"
                      min="0"
                      defaultValue={i}
                    />
                  </div>
                )}
              </div>
            ))}
          </Formulario>
        </Panel>
      </div>
      <ProcesoPanel
        key={proceso}
        proyectoId={id}
        seleccion={proceso}
        tipos={["ANALYZE_VIDEO_FACES", "FACE_SWAP_PREVIEW", "FACE_SWAP"]}
        revision={(p) => (
          <div className="space-y-4">
            {p.tipo === "FACE_SWAP_PREVIEW" &&
              typeof p.resultado?.vista_previa_activo_id === "string" &&
              typeof p.entrada?.foto_activo_id === "string" && (
                <ComparadorAntesDespues
                  antesActivoId={String(p.entrada.foto_activo_id)}
                  despuesActivoId={String(p.resultado.vista_previa_activo_id)}
                />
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
                    <Panel key={i}>
                      <p>
                        Rostro {i + 1} · {r.segundo} s
                      </p>
                      {r.miniatura_activo_id && (
                        <VistaActivo
                          id={r.miniatura_activo_id}
                          mime="image/png"
                          nombre={"Rostro " + (i + 1)}
                        />
                      )}
                      <Boton
                        onClick={() => {
                          if (typeof p.resultado?.video_activo_id === "string")
                            setVideoDestino(p.resultado.video_activo_id);
                          setFrame(r.frame_referencia);
                          setPos(r.posicion_rostro);
                          toast.info(`Rostro ${i + 1} seleccionado`);
                        }}
                      >
                        Seleccionar rostro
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
