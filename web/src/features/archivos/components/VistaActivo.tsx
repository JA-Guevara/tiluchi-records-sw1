import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { obtenerVista, descargarActivo } from "../api/archivos";
import { Boton, Aviso } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
export function VistaActivo({ id, mime, nombre }: { id: string; mime: string; nombre: string }) {
  const [abierto, setAbierto] = useState(false);
  const [error, setError] = useState("");
  const q = useQuery({
    queryKey: ["vista", id],
    queryFn: () => obtenerVista(id),
    enabled: abierto,
    staleTime: 0,
  });
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        <Boton type="button" onClick={() => setAbierto(!abierto)}>
          {abierto ? "Ocultar" : "Vista previa"}
        </Boton>
        <Boton
          type="button"
          onClick={() => {
            void descargarActivo(id).catch((e) => setError(mensajeParaUsuario(e)));
          }}
        >
          Descargar
        </Boton>
      </div>
      {error && <Aviso tono="error">{error}</Aviso>}
      {abierto &&
        (q.isError ? (
          <Aviso tono="error">{mensajeParaUsuario(q.error)}</Aviso>
        ) : q.data ? (
          mime.startsWith("audio/") ? (
            <audio controls src={q.data} className="w-full" />
          ) : mime.startsWith("video/") ? (
            <video controls src={q.data} className="max-h-80 w-full" />
          ) : mime.startsWith("image/") ? (
            <img src={q.data} alt={nombre} className="max-h-80 rounded-lg" />
          ) : (
            <a href={q.data} target="_blank" rel="noreferrer">
              Abrir archivo
            </a>
          )
        ) : (
          "Cargando..."
        ))}
    </div>
  );
}
