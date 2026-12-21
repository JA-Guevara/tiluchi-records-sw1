import { useEffect, useRef, useState } from "react";
import { Play, Scissors, Square } from "lucide-react";
import { obtenerBytesVista, obtenerVista, useRecortar } from "../api/archivos";
import { formatearDuracion } from "../model/etiquetas";
import { Aviso, Boton, Campo, useToast } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";

const BARRAS = 72;

/** MED-05 / MED-06: forma de onda interactiva con escucha previa del segmento y recorte visual. */
export function RecortadorOnda({
  proyectoId,
  activoId,
  mime,
  duracionTotal,
}: {
  proyectoId: string;
  activoId: string;
  mime: string;
  duracionTotal: number;
}) {
  const recortar = useRecortar(proyectoId);
  const toast = useToast();
  const esAudio = mime.startsWith("audio/");
  const [abierto, setAbierto] = useState(false);
  const [inicio, setInicio] = useState(0);
  const [fin, setFin] = useState(duracionTotal);
  const [nombre, setNombre] = useState("");
  const [urlAudio, setUrlAudio] = useState<string | null>(null);
  const [picos, setPicos] = useState<number[] | null>(null);
  const [cargandoOnda, setCargandoOnda] = useState(false);
  const [reproduciendo, setReproduciendo] = useState(false);
  const [error, setError] = useState("");
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  async function iniciarCargaOnda() {
    if (!esAudio || urlAudio || cargandoOnda) return;
    setCargandoOnda(true);
    try {
      const url = await obtenerVista(activoId);
      setUrlAudio(url);
      const Ctx =
        globalThis.AudioContext ||
        (globalThis as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!Ctx) return;
      const buf = await obtenerBytesVista(url);
      const ctx = new Ctx();
      try {
        const decoded = await ctx.decodeAudioData(buf);
        const canal = decoded.getChannelData(0);
        const paso = Math.max(1, Math.floor(canal.length / BARRAS));
        const calculados: number[] = [];
        for (let i = 0; i < BARRAS; i++) {
          let max = 0;
          const desde = i * paso;
          const hasta = Math.min(canal.length, desde + paso);
          for (let j = desde; j < hasta; j += Math.max(1, Math.floor(paso / 64))) {
            const v = Math.abs(canal[j]);
            if (v > max) max = v;
          }
          calculados.push(Math.max(0.08, Math.min(1, max)));
        }
        setPicos(calculados);
      } finally {
        await ctx.close();
      }
    } catch {
      // Si el navegador no puede decodificar la onda, los controles de rango siguen funcionando.
    } finally {
      setCargandoOnda(false);
    }
  }

  // Dibujar barras de la forma de onda marcando el segmento seleccionado
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !abierto) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const barras =
      picos ?? Array.from({ length: BARRAS }, (_, i) => 0.25 + 0.55 * Math.abs(Math.sin(i * 0.45)));
    const pctIni = duracionTotal > 0 ? inicio / duracionTotal : 0;
    const pctFin = duracionTotal > 0 ? fin / duracionTotal : 1;

    // Fondo sombreado de la ventana seleccionada
    ctx.fillStyle = "rgba(16, 185, 129, 0.14)";
    ctx.fillRect(pctIni * w, 0, Math.max(2, (pctFin - pctIni) * w), h);

    const anchoBarra = w / barras.length;
    barras.forEach((amp, i) => {
      const pos = i / barras.length;
      const dentro = pos >= pctIni && pos <= pctFin;
      const alto = Math.max(4, amp * (h - 10));
      ctx.fillStyle = dentro ? "#10b981" : "#71717a55";
      ctx.fillRect(i * anchoBarra + 1, (h - alto) / 2, Math.max(2, anchoBarra - 2), alto);
    });
  }, [abierto, picos, inicio, fin, duracionTotal]);

  function alternarEscucha() {
    const el = audioRef.current;
    if (!el || !urlAudio) return;
    if (reproduciendo) {
      el.pause();
      setReproduciendo(false);
      return;
    }
    el.currentTime = inicio;
    void el.play().then(() => setReproduciendo(true));
  }

  async function guardarRecorte(e: React.FormEvent) {
    e.preventDefault();
    if (fin <= inicio + 0.1) {
      setError("El tiempo final debe ser mayor que el inicial.");
      return;
    }
    setError("");
    try {
      await recortar.mutateAsync({
        activo_id: activoId,
        body: {
          inicio_segundos: Number(inicio.toFixed(2)),
          fin_segundos: Number(fin.toFixed(2)),
          nombre_salida: nombre.trim() || null,
        },
      });
      toast.exito("Recorte guardado", `${(fin - inicio).toFixed(1)} s añadidos a tu biblioteca.`);
      setNombre("");
      setAbierto(false);
    } catch (err) {
      setError(mensajeParaUsuario(err));
    }
  }

  return (
    <details
      open={abierto}
      onToggle={(e) => {
        const estaAbierto = (e.currentTarget as HTMLDetailsElement).open;
        setAbierto(estaAbierto);
        if (estaAbierto) void iniciarCargaOnda();
      }}
      className="rounded-xl border border-zinc-200 dark:border-zinc-800 px-3 py-2"
    >
      <summary className="cursor-pointer text-xs font-medium text-zinc-600 dark:text-zinc-300 flex items-center gap-1.5">
        <Scissors size={13} aria-hidden="true" /> Recortar con vista visual
      </summary>

      {abierto && (
        <form onSubmit={(e) => void guardarRecorte(e)} className="mt-3 space-y-3">
          <div className="space-y-1">
            <canvas
              ref={canvasRef}
              width={480}
              height={68}
              aria-label="Forma de onda del segmento seleccionado"
              className="w-full h-16 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950"
            />
            <div className="flex flex-wrap items-center justify-between text-xs text-zinc-500">
              <span>
                Segmento: <strong>{formatearDuracion(inicio) ?? "0 s"}</strong> →{" "}
                <strong>{formatearDuracion(fin) ?? `${fin.toFixed(1)} s`}</strong> (
                {(fin - inicio).toFixed(1)} s)
              </span>
              {cargandoOnda && <span>Analizando onda…</span>}
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-3">
            <label className="block space-y-1 text-xs font-medium">
              <span className="flex justify-between">
                <span>Inicio</span>
                <span>{inicio.toFixed(1)} s</span>
              </span>
              <input
                type="range"
                min={0}
                max={Math.max(0.1, duracionTotal - 0.5)}
                step={0.1}
                value={inicio}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  setInicio(Math.min(v, fin - 0.5));
                }}
                className="w-full accent-brand-500"
              />
            </label>
            <label className="block space-y-1 text-xs font-medium">
              <span className="flex justify-between">
                <span>Fin</span>
                <span>{fin.toFixed(1)} s</span>
              </span>
              <input
                type="range"
                min={0.5}
                max={duracionTotal}
                step={0.1}
                value={fin}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  setFin(Math.max(v, inicio + 0.5));
                }}
                className="w-full accent-brand-500"
              />
            </label>
          </div>

          <Campo
            etiqueta="Nombre del recorte (opcional)"
            value={nombre}
            onChange={(e) => setNombre(e.target.value)}
            placeholder="Ej.: estribillo.wav"
          />

          {error && <Aviso tono="error">{error}</Aviso>}

          {esAudio && urlAudio && (
            <audio
              ref={audioRef}
              src={urlAudio}
              preload="metadata"
              className="hidden"
              onEnded={() => setReproduciendo(false)}
              onTimeUpdate={(e) => {
                if (e.currentTarget.currentTime >= fin) {
                  e.currentTarget.pause();
                  setReproduciendo(false);
                }
              }}
            />
          )}
          <div className="flex flex-wrap gap-2">
            {esAudio && urlAudio && (
              <Boton
                variante="secundario"
                className="text-xs px-3 py-1.5"
                onClick={alternarEscucha}
              >
                {reproduciendo ? (
                  <>
                    <Square size={13} aria-hidden="true" /> Detener
                  </>
                ) : (
                  <>
                    <Play size={13} aria-hidden="true" /> Escuchar segmento
                  </>
                )}
              </Boton>
            )}
            <Boton type="submit" className="text-xs px-3 py-1.5" cargando={recortar.isPending}>
              Guardar recorte
            </Boton>
          </div>
        </form>
      )}
    </details>
  );
}
