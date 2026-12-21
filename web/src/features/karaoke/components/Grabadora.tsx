import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSubirActivo, useArchivos, obtenerVista } from "@/features/archivos";
import { fixWebmDuration } from "@fix-webm-duration/fix";
import { Boton, Aviso, Panel, Selector } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
export function Grabadora({ proyectoId }: { proyectoId: string }) {
  const rec = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const partes = useRef<Blob[]>([]);
  const inicio = useRef(0);
  const player = useRef<HTMLMediaElement | null>(null);
  const cam = useRef<HTMLVideoElement>(null);
  const [grabando, setGrabando] = useState(false);
  const [preparando, setPreparando] = useState(false);
  const [video, setVideo] = useState(false);
  const [pista, setPista] = useState("");
  const [archivo, setArchivo] = useState<File | null>(null);
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const subir = useSubirActivo(proyectoId);
  const activos = useArchivos(proyectoId);
  const vista = useQuery({
    queryKey: ["pista-grabacion", pista],
    queryFn: () => obtenerVista(pista),
    enabled: !!pista,
    staleTime: 0,
  });
  useEffect(
    () => () => {
      if (rec.current?.state === "recording") {
        rec.current.onstop = null;
        rec.current.stop();
      }
      stream.current?.getTracks().forEach((t) => t.stop());
    },
    [],
  );
  useEffect(
    () => () => {
      if (url) URL.revokeObjectURL(url);
    },
    [url],
  );
  async function iniciar() {
    setError("");
    setArchivo(null);
    setUrl("");
    setPreparando(true);
    try {
      if (pista && !vista.data) throw new Error("Espera a que se cargue la pista.");
      stream.current = await navigator.mediaDevices.getUserMedia({ audio: true, video });
      if (cam.current && video) cam.current.srcObject = stream.current;
      const r = new MediaRecorder(stream.current);
      rec.current = r;
      partes.current = [];
      r.ondataavailable = (e) => {
        if (e.data.size) partes.current.push(e.data);
      };
      r.onstop = () => {
        const duracion = performance.now() - inicio.current;
        stream.current?.getTracks().forEach((t) => t.stop());
        player.current?.pause();
        setGrabando(false);
        setPreparando(true);
        void (async () => {
          try {
            const mime = r.mimeType.split(";")[0] || "audio/webm";
            const blob = new Blob(partes.current, { type: mime });
            const corregido = mime.includes("webm")
              ? await fixWebmDuration(blob, Math.round(duracion))
              : blob;
            const extension = mime.includes("webm")
              ? "webm"
              : mime.includes("mp4")
                ? "mp4"
                : mime.includes("ogg")
                  ? "ogg"
                  : "audio";
            const toma = new File([corregido], "toma-" + Date.now() + "." + extension, {
              type: mime,
            });
            setArchivo(toma);
            setUrl(URL.createObjectURL(toma));
          } catch (e) {
            setError(mensajeParaUsuario(e));
          } finally {
            setPreparando(false);
          }
        })();
      };
      inicio.current = performance.now();
      r.start();
      setGrabando(true);
      if (player.current && pista) {
        player.current.currentTime = 0;
        try {
          await player.current.play();
        } catch {
          setError(
            "No se pudo reproducir la pista. Puedes detener la grabación o reproducirla manualmente.",
          );
        }
      }
    } catch (e) {
      stream.current?.getTracks().forEach((t) => t.stop());
      setError(mensajeParaUsuario(e));
    } finally {
      setPreparando(false);
    }
  }
  const actual = activos.data?.find((a) => a.id === pista);
  return (
    <Panel data-tour="grabar" className="space-y-3">
      <h2 className="font-semibold">Grabar una toma</h2>
      <p className="text-sm text-zinc-500">
        Selecciona un karaoke o instrumental para cantar sincronizado. Usa audífonos para evitar
        eco.
      </p>
      <Selector
        etiqueta="Pista de acompañamiento (opcional)"
        value={pista}
        disabled={grabando || preparando}
        onChange={(e) => setPista(e.target.value)}
      >
        <option value="">Sin acompañamiento</option>
        {activos.data
          ?.filter(
            (a) => a.estado === "READY" && ["KARAOKE_VIDEO", "INSTRUMENTAL_STEM"].includes(a.tipo),
          )
          .map((a) => (
            <option key={a.id} value={a.id}>
              {a.nombre_archivo}
            </option>
          ))}
      </Selector>
      {vista.data &&
        (actual?.tipo_mime.startsWith("video") ? (
          <video
            ref={(e) => {
              player.current = e;
            }}
            src={vista.data}
            controls
            className="w-full max-h-64"
            onEnded={() => {
              if (rec.current?.state === "recording") rec.current.stop();
            }}
          />
        ) : (
          <audio
            ref={(e) => {
              player.current = e;
            }}
            src={vista.data}
            controls
            className="w-full"
            onEnded={() => {
              if (rec.current?.state === "recording") rec.current.stop();
            }}
          />
        ))}
      <label className="flex gap-2 text-sm">
        <input
          type="checkbox"
          checked={video}
          disabled={grabando || preparando}
          onChange={(e) => setVideo(e.target.checked)}
        />{" "}
        Incluir cámara
      </label>
      {video && (
        <video
          ref={cam}
          autoPlay
          muted
          playsInline
          className={"w-full max-h-48 rounded-lg " + (grabando ? "" : "hidden")}
        />
      )}
      <div className="flex gap-2">
        <Boton
          disabled={grabando || preparando || (!!pista && !vista.data)}
          onClick={() => void iniciar()}
        >
          Iniciar grabación
        </Boton>
        <Boton variante="secundario" disabled={!grabando} onClick={() => rec.current?.stop()}>
          Detener
        </Boton>
      </div>
      {grabando && <p className="text-red-600">● Grabando</p>}
      {preparando && <p>Preparando grabación...</p>}
      {archivo && url && (
        <>
          {archivo.type.startsWith("video") ? (
            <video controls src={url} className="w-full max-h-64" />
          ) : (
            <audio controls src={url} className="w-full" />
          )}
          <Boton
            disabled={subir.isPending}
            onClick={() => {
              void subir
                .mutateAsync({ archivo, tipo: "RECORDED_TAKE" })
                .then(() => {
                  setArchivo(null);
                  setUrl("");
                })
                .catch((e) => setError(mensajeParaUsuario(e)));
            }}
          >
            Guardar toma en proyecto
          </Boton>
        </>
      )}
      {error && <Aviso tono="error">{error}</Aviso>}
    </Panel>
  );
}
