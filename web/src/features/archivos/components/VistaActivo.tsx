import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, Eye, EyeOff } from "lucide-react";
import { obtenerVista, descargarActivo } from "../api/archivos";
import { Boton, Aviso } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";

export function VistaActivo({
  id,
  mime,
  nombre,
  abiertoPorDefecto = false,
  ocultarToggle = false,
}: {
  id: string;
  mime: string;
  nombre: string;
  abiertoPorDefecto?: boolean;
  ocultarToggle?: boolean;
}) {
  const [abierto, setAbierto] = useState(abiertoPorDefecto);
  const [error, setError] = useState("");
  const q = useQuery({
    queryKey: ["vista", id],
    queryFn: () => obtenerVista(id),
    enabled: abierto,
    staleTime: 60_000,
  });

  const esVideo = mime.startsWith("video/");
  const esAudio = mime.startsWith("audio/");
  const esImagen = mime.startsWith("image/");

  return (
    <div className="space-y-3">
      {abierto &&
        (q.isError ? (
          <Aviso tono="error">{mensajeParaUsuario(q.error)}</Aviso>
        ) : q.data ? (
          esAudio ? (
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950/70 p-2.5">
              <audio controls src={q.data} className="w-full h-10" />
            </div>
          ) : esVideo ? (
            <div className="overflow-hidden rounded-xl border border-zinc-200 dark:border-zinc-800 bg-black">
              <video controls playsInline src={q.data} className="max-h-[420px] w-full mx-auto" />
            </div>
          ) : esImagen ? (
            <div className="overflow-hidden rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-950/40">
              <img
                src={q.data}
                alt={nombre}
                className="max-h-72 w-full object-contain mx-auto"
                loading="lazy"
              />
            </div>
          ) : (
            <a
              href={q.data}
              target="_blank"
              rel="noreferrer"
              className="text-sm font-medium text-brand-600 dark:text-brand-400 hover:underline"
            >
              Abrir archivo en nueva pestaña
            </a>
          )
        ) : (
          <div className="h-24 rounded-xl bg-zinc-200/70 dark:bg-zinc-800/70 animate-pulse flex items-center justify-center text-xs text-zinc-500">
            Cargando vista previa…
          </div>
        ))}

      <div className="flex flex-wrap items-center gap-2">
        {!ocultarToggle && (
          <Boton
            type="button"
            variante="secundario"
            className="text-xs px-3 py-1.5"
            onClick={() => setAbierto(!abierto)}
          >
            {abierto ? (
              <>
                <EyeOff size={14} aria-hidden="true" /> Ocultar
              </>
            ) : (
              <>
                <Eye size={14} aria-hidden="true" /> Vista previa
              </>
            )}
          </Boton>
        )}
        <Boton
          type="button"
          variante={abiertoPorDefecto ? "primario" : "secundario"}
          className="text-xs px-3 py-1.5"
          onClick={() => {
            void descargarActivo(id).catch((e) => setError(mensajeParaUsuario(e)));
          }}
        >
          <Download size={14} aria-hidden="true" /> Descargar
        </Boton>
      </div>
      {error && <Aviso tono="error">{error}</Aviso>}
    </div>
  );
}
