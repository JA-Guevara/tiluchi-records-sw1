import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { useQueryClient } from "@tanstack/react-query";
import {
  Check,
  Copy,
  EyeOff,
  Maximize2,
  Minimize2,
  RotateCcw,
  Send,
  Square,
  X,
} from "lucide-react";
import { useAvisos } from "@/features/notificaciones";
import { mensajeParaUsuario } from "@/shared/api/errores";
import { Boton, IconoTiluchi, Insignia, useToast } from "@/shared/ui";
import { conversar, ejecutarAccionConfirmada } from "../api/asistente";
import {
  chipsPorPantalla,
  etiquetaProveedor,
  resolverContextoDesdeRuta,
  sugerenciaProactivaDesdeAviso,
  type AccionAsistente,
  type SugerenciaProactiva,
} from "../model/contexto";
import { TextoAsistente, limpiarTextoAsistente } from "./TextoAsistente";

interface MensajeLocal {
  id: string;
  rol: "user" | "assistant";
  contenido: string;
  proveedor?: string;
  acciones?: AccionAsistente[];
}

const CLAVE_OCULTO = "tiluchi-asistente-oculto";

/**
 * IA-01 a IA-09 y IA-13: burbuja flotante dinámica de Tiluchi en todas las pantallas con sesión.
 * Conoce la ruta/proyecto actual, ofrece chips por pantalla, acciones confirmables y avisos proactivos.
 */
export function BurbujaAsistente() {
  const { pathname, search } = useLocation();
  const navegar = useNavigate();
  const cache = useQueryClient();
  const toast = useToast();
  const avisos = useAvisos();

  const ctx = useMemo(() => resolverContextoDesdeRuta(pathname, search), [pathname, search]);
  const chips = useMemo(() => chipsPorPantalla(ctx.pantalla), [ctx.pantalla]);

  const [abierto, setAbierto] = useState(false);
  const [ampliado, setAmpliado] = useState(false);
  const [oculto, setOculto] = useState(() => localStorage.getItem(CLAVE_OCULTO) === "1");
  const [convId, setConvId] = useState<string | null>(null);
  const [mensajes, setMensajes] = useState<MensajeLocal[]>([]);
  const [borrador, setBorrador] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [ultimoProveedor, setUltimoProveedor] = useState<string | null>(null);
  const [ejecutandoAccion, setEjecutandoAccion] = useState<string | null>(null);
  const [avisosVistos, setAvisosVistos] = useState<Set<string>>(() => new Set());
  const [sugerenciaOcultaId, setSugerenciaOcultaId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const finalRef = useRef<HTMLDivElement>(null);

  const sugerencia = useMemo<SugerenciaProactiva | null>(() => {
    const lista = avisos.data ?? [];
    const resueltosProceso = new Map<string, number>();
    const resueltosEnlace = new Map<string, number>();
    for (const a of lista) {
      if (a.tipo === "PROCESO_COMPLETADO" || a.tipo === "PROCESO_CANCELADO") {
        const ts = Date.parse(a.creada_en) || 0;
        if (a.proceso_id) {
          resueltosProceso.set(a.proceso_id, Math.max(resueltosProceso.get(a.proceso_id) ?? 0, ts));
        } else if (a.enlace) {
          resueltosEnlace.set(a.enlace, Math.max(resueltosEnlace.get(a.enlace) ?? 0, ts));
        }
      }
    }
    for (const a of lista) {
      if (a.leida_en || avisosVistos.has(a.id)) continue;
      const ts = Date.parse(a.creada_en) || 0;
      if (a.proceso_id && (resueltosProceso.get(a.proceso_id) ?? -1) >= ts) continue;
      if (!a.proceso_id && a.enlace && (resueltosEnlace.get(a.enlace) ?? -1) > ts) continue;
      const s = sugerenciaProactivaDesdeAviso(a);
      if (s) return s;
    }
    return null;
  }, [avisos.data, avisosVistos]);

  const idSugerencia = sugerencia?.id ?? null;
  const tarjetaProactivaVisible = Boolean(idSugerencia && sugerenciaOcultaId !== idSugerencia);

  // Auto-oculta la tarjeta flotante tras 8 s (la insignia permanece en la burbuja).
  useEffect(() => {
    if (!idSugerencia || abierto) return;
    const t = window.setTimeout(() => setSugerenciaOcultaId(idSugerencia), 8000);
    return () => window.clearTimeout(t);
  }, [idSugerencia, abierto]);

  // Atajo global Ctrl+/ (IA-13) y Escape para cerrar (RNF-A11Y-02).
  useEffect(() => {
    const alTecla = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "/") {
        e.preventDefault();
        setOculto(false);
        localStorage.removeItem(CLAVE_OCULTO);
        setAbierto((v) => !v);
      } else if (e.key === "Escape" && abierto) {
        setAbierto(false);
      }
    };
    window.addEventListener("keydown", alTecla);
    return () => window.removeEventListener("keydown", alTecla);
  }, [abierto]);

  useEffect(() => {
    finalRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [mensajes, ocupado]);

  useEffect(() => () => abortRef.current?.abort(), []);

  // En la página dedicada /asistente no duplicamos la burbuja abierta.
  if (pathname === "/asistente") return null;

  const provInfo = etiquetaProveedor(ultimoProveedor);

  async function enviarMensaje(textoOpcional?: string) {
    const texto = (textoOpcional ?? borrador).trim();
    if (!texto || ocupado) return;
    setBorrador("");
    setOcupado(true);
    const idUser = `u-${Date.now()}`;
    const idAsist = `a-${Date.now()}`;
    setMensajes((prev) => [
      ...prev,
      { id: idUser, rol: "user", contenido: texto },
      { id: idAsist, rol: "assistant", contenido: "" },
    ]);

    abortRef.current = new AbortController();
    let provLocal = "";
    try {
      await conversar(
        {
          mensaje: texto,
          proyecto_id: ctx.proyecto_id,
          conversacion_id: convId,
          stream: true,
          contexto: {
            pantalla: ctx.pantalla,
            proyecto_id: ctx.proyecto_id,
            proceso_id: ctx.proceso_id,
          },
        },
        abortRef.current.signal,
        (fragmento) => {
          setMensajes((prev) =>
            prev.map((m) => (m.id === idAsist ? { ...m, contenido: m.contenido + fragmento } : m)),
          );
        },
        (id, prov) => {
          setConvId(id);
          provLocal = prov;
          setUltimoProveedor(prov);
          setMensajes((prev) =>
            prev.map((m) => (m.id === idAsist ? { ...m, proveedor: prov } : m)),
          );
        },
        (acciones) => {
          setMensajes((prev) => prev.map((m) => (m.id === idAsist ? { ...m, acciones } : m)));
        },
        (id, prov) => {
          setConvId(id);
          provLocal = prov;
          setUltimoProveedor(prov);
          setMensajes((prev) =>
            prev.map((m) => (m.id === idAsist ? { ...m, proveedor: prov } : m)),
          );
        },
      );
      if (provLocal) setUltimoProveedor(provLocal);
    } catch (e) {
      if (!abortRef.current.signal.aborted) {
        const msg = mensajeParaUsuario(e);
        setMensajes((prev) =>
          prev.map((m) =>
            m.id === idAsist ? { ...m, contenido: m.contenido || `No pude responder: ${msg}` } : m,
          ),
        );
      }
    } finally {
      setOcupado(false);
    }
  }

  async function confirmarAccion(msgId: string, idx: number, accion: AccionAsistente) {
    const clave = `${msgId}-${idx}`;
    setEjecutandoAccion(clave);
    try {
      const res = await ejecutarAccionConfirmada(accion);
      toast.exito(accion.titulo, res.mensaje);
      setMensajes((prev) =>
        prev.map((m) =>
          m.id === msgId ? { ...m, acciones: m.acciones?.filter((_, i) => i !== idx) } : m,
        ),
      );
      await cache.invalidateQueries();
      if (res.navegarA) navegar(res.navegarA);
    } catch (e) {
      toast.error("No se pudo ejecutar la acción", mensajeParaUsuario(e));
    } finally {
      setEjecutandoAccion(null);
    }
  }

  function descartarAccion(msgId: string, idx: number) {
    setMensajes((prev) =>
      prev.map((m) =>
        m.id === msgId ? { ...m, acciones: m.acciones?.filter((_, i) => i !== idx) } : m,
      ),
    );
  }

  function ocultarBurbuja() {
    setAbierto(false);
    setOculto(true);
    localStorage.setItem(CLAVE_OCULTO, "1");
    toast.info("Tiluchi oculto", "Presiona Ctrl+/ cuando quieras volver a abrirlo.");
  }

  if (oculto) {
    return (
      <button
        type="button"
        onClick={() => {
          setOculto(false);
          localStorage.removeItem(CLAVE_OCULTO);
          setAbierto(true);
        }}
        aria-label="Mostrar asistente Tiluchi (Ctrl+/)"
        className="fixed bottom-4 right-4 z-40 rounded-full border border-zinc-300 dark:border-zinc-700 bg-white/90 dark:bg-zinc-900/90 px-3 py-1.5 text-xs font-medium text-zinc-700 dark:text-zinc-300 shadow-md hover:border-brand-500"
      >
        Tiluchi (Ctrl+/)
      </button>
    );
  }

  return (
    <div className="fixed bottom-4 right-4 z-40 flex flex-col items-end gap-2.5">
      {!abierto && sugerencia && tarjetaProactivaVisible && (
        <div
          role="status"
          className="w-72 rounded-2xl border border-brand-400/60 bg-white dark:bg-zinc-900 p-3.5 shadow-xl space-y-2.5 animate-aparecer"
        >
          <div className="flex items-start justify-between gap-2">
            <p className="text-xs font-medium text-zinc-800 dark:text-zinc-200 leading-snug">
              {sugerencia.texto}
            </p>
            <button
              type="button"
              aria-label="Descartar sugerencia"
              onClick={() => setAvisosVistos((s) => new Set(s).add(sugerencia.id))}
              className="text-zinc-400 hover:text-zinc-700 dark:hover:text-zinc-200"
            >
              <X size={14} />
            </button>
          </div>
          <div className="flex gap-2">
            <Boton
              className="px-3 py-1.5 text-xs"
              onClick={() => {
                setAvisosVistos((s) => new Set(s).add(sugerencia.id));
                setAbierto(true);
                void enviarMensaje(sugerencia.pregunta);
              }}
            >
              Preguntar a Tiluchi
            </Boton>
            {sugerencia.enlace && (
              <Boton
                variante="secundario"
                className="px-3 py-1.5 text-xs"
                onClick={() => {
                  setAvisosVistos((s) => new Set(s).add(sugerencia.id));
                  navegar(sugerencia.enlace!);
                }}
              >
                Abrir
              </Boton>
            )}
          </div>
        </div>
      )}

      {abierto && (
        <section
          role="dialog"
          aria-label="Asistente creativo Tiluchi"
          className={
            "flex flex-col rounded-2xl border border-zinc-200 dark:border-zinc-700 bg-white dark:bg-zinc-900 shadow-2xl overflow-hidden animate-aparecer " +
            (ampliado
              ? "w-[min(94vw,540px)] h-[min(82vh,680px)]"
              : "w-[min(94vw,400px)] h-[min(76vh,560px)]")
          }
        >
          <header className="flex items-center justify-between gap-2 border-b border-zinc-200 dark:border-zinc-800 bg-brand-50/70 dark:bg-brand-950/60 px-4 py-3">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-500 text-zinc-950">
                <IconoTiluchi size={22} />
              </span>
              <div className="min-w-0">
                <p className="text-sm font-semibold truncate">Tiluchi</p>
                <p className="text-[11px] text-zinc-600 dark:text-zinc-400 truncate">
                  Viendo: {ctx.etiqueta}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                title="Nueva conversación"
                aria-label="Nueva conversación"
                onClick={() => {
                  abortRef.current?.abort();
                  setConvId(null);
                  setMensajes([]);
                  setUltimoProveedor(null);
                }}
                className="rounded-lg p-1.5 text-zinc-600 dark:text-zinc-400 hover:bg-black/5 dark:hover:bg-white/10"
              >
                <RotateCcw size={15} />
              </button>
              <button
                type="button"
                title={ampliado ? "Tamaño normal" : "Ampliar"}
                aria-label={ampliado ? "Tamaño normal" : "Ampliar"}
                onClick={() => setAmpliado((v) => !v)}
                className="hidden sm:inline-flex rounded-lg p-1.5 text-zinc-600 dark:text-zinc-400 hover:bg-black/5 dark:hover:bg-white/10"
              >
                {ampliado ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
              </button>
              <button
                type="button"
                title="Ocultar burbuja"
                aria-label="Ocultar burbuja"
                onClick={ocultarBurbuja}
                className="rounded-lg p-1.5 text-zinc-600 dark:text-zinc-400 hover:bg-black/5 dark:hover:bg-white/10"
              >
                <EyeOff size={15} />
              </button>
              <button
                type="button"
                title="Cerrar (Esc)"
                aria-label="Cerrar asistente"
                onClick={() => setAbierto(false)}
                className="rounded-lg p-1.5 text-zinc-600 dark:text-zinc-400 hover:bg-black/5 dark:hover:bg-white/10"
              >
                <X size={16} />
              </button>
            </div>
          </header>

          {provInfo.esRespaldo && (
            <div className="bg-amber-50 dark:bg-amber-950/50 border-b border-amber-200 dark:border-amber-900 px-3 py-1.5 text-[11px] text-amber-900 dark:text-amber-200">
              Respuesta de la guía local (sin IA generativa activa ahora).
            </div>
          )}

          <div className="flex-1 overflow-y-auto p-3.5 space-y-3" aria-live="polite">
            {mensajes.length === 0 && (
              <div className="space-y-3 py-2">
                <p className="text-sm text-zinc-700 dark:text-zinc-300">
                  ¡Hola! Soy <strong>Tiluchi</strong>. Ya veo que estás en{" "}
                  <strong>{ctx.etiqueta}</strong>. ¿En qué te ayudo?
                </p>
                <div className="flex flex-wrap gap-2">
                  {chips.map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      disabled={ocupado}
                      onClick={() => void enviarMensaje(chip)}
                      className="rounded-full border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-left text-zinc-700 dark:text-zinc-300 hover:border-brand-500 hover:text-brand-600 dark:hover:text-brand-400 transition"
                    >
                      {chip}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {mensajes.map((m) => {
              const info = etiquetaProveedor(m.proveedor ?? null);
              return (
                <div
                  key={m.id}
                  className={
                    "rounded-2xl p-3 text-sm whitespace-pre-wrap space-y-2 " +
                    (m.rol === "user"
                      ? "bg-brand-500 text-zinc-950 font-medium ml-8"
                      : "bg-zinc-100 dark:bg-zinc-800/90 text-zinc-900 dark:text-zinc-100 mr-4")
                  }
                >
                  {m.rol === "assistant" && (
                    <div className="flex items-center justify-between gap-2 text-[11px] text-zinc-500 dark:text-zinc-400">
                      <span>{info.texto || "Tiluchi"}</span>
                      {m.contenido && (
                        <button
                          type="button"
                          aria-label="Copiar respuesta"
                          onClick={() =>
                            void navigator.clipboard
                              ?.writeText(limpiarTextoAsistente(m.contenido))
                              .then(() => toast.info("Respuesta copiada"))
                          }
                          className="hover:text-brand-500"
                        >
                          <Copy size={13} />
                        </button>
                      )}
                    </div>
                  )}
                  {m.rol === "assistant" ? (
                    m.contenido ? (
                      <TextoAsistente texto={m.contenido} />
                    ) : ocupado ? (
                      <p className="text-zinc-500">Pensando…</p>
                    ) : null
                  ) : (
                    <p>{m.contenido}</p>
                  )}

                  {m.acciones && m.acciones.length > 0 && (
                    <div className="space-y-2 pt-1">
                      {m.acciones.map((acc, idx) => {
                        const clave = `${m.id}-${idx}`;
                        return (
                          <div
                            key={clave}
                            className="rounded-xl border border-brand-400/50 bg-white dark:bg-zinc-900 p-2.5 space-y-2"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-xs font-semibold">{acc.titulo}</span>
                              <Insignia tono="marca">Acción sugerida</Insignia>
                            </div>
                            <p className="text-xs text-zinc-600 dark:text-zinc-400">
                              {acc.descripcion}
                            </p>
                            <div className="flex gap-2">
                              <Boton
                                className="px-3 py-1 text-xs"
                                cargando={ejecutandoAccion === clave}
                                disabled={Boolean(ejecutandoAccion)}
                                onClick={() => void confirmarAccion(m.id, idx, acc)}
                              >
                                <Check size={13} aria-hidden="true" /> Confirmar
                              </Boton>
                              <Boton
                                variante="secundario"
                                className="px-3 py-1 text-xs"
                                disabled={Boolean(ejecutandoAccion)}
                                onClick={() => descartarAccion(m.id, idx)}
                              >
                                Descartar
                              </Boton>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
            <div ref={finalRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void enviarMensaje();
            }}
            className="flex items-center gap-2 border-t border-zinc-200 dark:border-zinc-800 p-2.5"
          >
            <input
              type="text"
              value={borrador}
              onChange={(e) => setBorrador(e.target.value)}
              placeholder="Pregúntale a Tiluchi…"
              aria-label="Mensaje para Tiluchi"
              disabled={ocupado}
              className="flex-1 rounded-xl border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            />
            {ocupado ? (
              <Boton
                variante="secundario"
                aria-label="Detener respuesta"
                className="px-3 py-2"
                onClick={() => abortRef.current?.abort()}
              >
                <Square size={15} />
              </Boton>
            ) : (
              <Boton
                type="submit"
                aria-label="Enviar mensaje a Tiluchi"
                className="px-3 py-2"
                disabled={!borrador.trim()}
              >
                <Send size={15} />
              </Boton>
            )}
          </form>
        </section>
      )}

      <button
        type="button"
        onClick={() => setAbierto((v) => !v)}
        aria-label={abierto ? "Minimizar asistente Tiluchi" : "Abrir asistente Tiluchi (Ctrl+/)"}
        aria-expanded={abierto}
        className={
          "relative flex h-14 w-14 items-center justify-center rounded-full bg-brand-500 text-zinc-950 shadow-xl transition hover:bg-brand-400 active:scale-95 " +
          (ocupado ? "ring-4 ring-brand-400/50" : !abierto ? "animate-tiluchi-latido" : "")
        }
      >
        <IconoTiluchi size={30} />
        {sugerencia && !abierto && (
          <span
            aria-label="Tiene una sugerencia"
            className="absolute -top-0.5 -right-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white"
          >
            !
          </span>
        )}
        {provInfo.esRespaldo && !sugerencia && (
          <span
            title="Guía local activa"
            className="absolute bottom-0 right-0 h-3.5 w-3.5 rounded-full border-2 border-zinc-950 bg-amber-400"
          />
        )}
      </button>
    </div>
  );
}
