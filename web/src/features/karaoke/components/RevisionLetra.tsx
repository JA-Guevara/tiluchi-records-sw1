import { useState } from "react";
import { useRevisarLetra, exportarSubtitulos } from "../api/karaoke";
import { Campo, Formulario, Texto, Boton, Aviso, valor, numero } from "@/shared/ui";
import type { Dto } from "@/shared/api/tipos";
import { mensajeParaUsuario } from "@/shared/api/errores";
export function RevisionLetra({
  proyectoId,
  proceso,
}: {
  proyectoId: string;
  proceso: Dto<"ProcesoDetalleSalida">;
}) {
  const revisar = useRevisarLetra(proyectoId, proceso.id);
  const segmentos = Array.isArray(proceso.estado_intermedio.segmentos)
    ? (proceso.estado_intermedio.segmentos as Dto<"SegmentoEditadoEntrada">[])
    : [];
  const [error, setError] = useState("");
  if (proceso.tipo !== "GENERATE_KARAOKE") return null;
  return (
    <div className="space-y-3">
      {proceso.estado === "WAITING_USER" && (
        <>
          <h3 className="font-semibold">Revisar letra y sincronización</h3>
          <Formulario
            texto="Aprobar letra y continuar"
            enviar={(d) => {
              const manual = valor(d, "manual");
              return revisar.mutateAsync({
                letra_manual: manual || null,
                segmentos: manual
                  ? null
                  : segmentos.map((s, i) => ({
                      ...s,
                      inicio: numero(d, "i" + i),
                      fin: numero(d, "f" + i),
                      texto: valor(d, "t" + i),
                      traduccion: valor(d, "tr" + i) || null,
                      palabras: s.texto === valor(d, "t" + i) ? s.palabras : [],
                    })),
                aprobar_y_continuar: true,
              });
            }}
          >
            <div className="max-h-96 overflow-auto space-y-2">
              {segmentos.map((s, i) => (
                <div key={i} className="grid grid-cols-2 md:grid-cols-4 gap-2 border-b py-2">
                  <Campo
                    etiqueta="Inicio"
                    name={"i" + i}
                    type="number"
                    step="0.01"
                    defaultValue={s.inicio}
                  />
                  <Campo
                    etiqueta="Fin"
                    name={"f" + i}
                    type="number"
                    step="0.01"
                    defaultValue={s.fin}
                  />
                  <Campo etiqueta="Letra" name={"t" + i} defaultValue={s.texto} required />
                  <Campo etiqueta="Traducción" name={"tr" + i} defaultValue={s.traduccion ?? ""} />
                </div>
              ))}
            </div>
            <Texto etiqueta="O reemplazar con letra manual" nombre="manual" />
          </Formulario>
        </>
      )}
      {segmentos.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {(["lrc", "srt", "ass"] as const).map((f) => (
            <Boton
              key={f}
              variante="secundario"
              onClick={() =>
                void exportarSubtitulos(proyectoId, proceso.id, f).catch((e) =>
                  setError(mensajeParaUsuario(e)),
                )
              }
            >
              Exportar {f.toUpperCase()}
            </Boton>
          ))}
        </div>
      )}
      {error && <Aviso tono="error">{error}</Aviso>}
    </div>
  );
}
