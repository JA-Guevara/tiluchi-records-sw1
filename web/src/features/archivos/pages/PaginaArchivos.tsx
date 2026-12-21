import { useState } from "react";
import { useParams } from "react-router";
import { FolderOpen } from "lucide-react";
import { useArchivos, useSubirActivo, useEliminarActivo, useRecortar } from "../api/archivos";
import { VistaActivo } from "../components/VistaActivo";
import {
  Panel,
  Encabezado,
  ResultadoConsulta,
  Formulario,
  Campo,
  Selector,
  Boton,
  Aviso,
  DialogoConfirmacion,
  EstadoVacio,
  useToast,
  valor,
  numero,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
export function PaginaArchivos() {
  const id = useParams().proyectoId ?? "";
  const q = useArchivos(id);
  const subir = useSubirActivo(id);
  const eliminar = useEliminarActivo(id);
  const recortar = useRecortar(id);
  const toast = useToast();
  const [progreso, setProgreso] = useState(0);
  const [filtro, setFiltro] = useState("");
  const [origen, setOrigen] = useState("");
  const [error, setError] = useState("");
  const [porEliminar, setPorEliminar] = useState<{ id: string; nombre: string } | null>(null);
  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Biblioteca del proyecto"
        descripcion="Importa y administra audios, vídeos e imágenes."
      />
      <Panel data-tour="subir-archivo">
        <Formulario
          texto="Subir archivo"
          reset
          enviar={async (d) => {
            const archivo = d.get("archivo");
            if (!(archivo instanceof File) || !archivo.size)
              throw new Error("Selecciona un archivo");
            setProgreso(0);
            await subir.mutateAsync({ archivo, tipo: valor(d, "tipo"), progreso: setProgreso });
          }}
        >
          <Selector etiqueta="Uso del archivo" name="tipo">
            <option value="ORIGINAL_AUDIO">Audio original</option>
            <option value="ORIGINAL_VIDEO">Vídeo original</option>
            <option value="FACE_SWAP_SOURCE_IMAGE">Foto para reemplazo</option>
            <option value="FACE_SWAP_SOURCE_VIDEO">Vídeo para reemplazo</option>
            <option value="PROJECT_COVER_IMAGE">Portada</option>
            <option value="STORYBOARD_SCENE_IMAGE">Imagen de escena</option>
            <option value="RECORDED_TAKE">Grabación de voz</option>
          </Selector>
          <Campo
            etiqueta="Archivo"
            name="archivo"
            type="file"
            required
            accept="audio/*,video/*,image/*"
          />
          {subir.isPending && <progress value={progreso} max={100} className="w-full" />}
        </Formulario>
      </Panel>
      <div className="grid sm:grid-cols-2 gap-3">
        <Campo etiqueta="Buscar" value={filtro} onChange={(e) => setFiltro(e.target.value)} />
        <Selector etiqueta="Origen" value={origen} onChange={(e) => setOrigen(e.target.value)}>
          <option value="">Todos</option>
          <option value="UPLOADED">Subidos</option>
          <option value="GENERATED">Generados</option>
        </Selector>
      </div>
      {error && <Aviso tono="error">{error}</Aviso>}
      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        <div data-tour="biblioteca" className="grid xl:grid-cols-2 gap-4">
          {q.data
            ?.filter(
              (a) =>
                a.nombre_archivo.toLowerCase().includes(filtro.toLowerCase()) &&
                (!origen || a.origen === origen),
            )
            .map((a) => (
              <Panel key={a.id}>
                <div className="flex justify-between gap-2">
                  <div>
                    <h2 className="font-semibold break-all">{a.nombre_archivo}</h2>
                    <p className="text-xs text-zinc-500">
                      {a.tipo} · {a.estado} · {Math.round((a.tamano_bytes ?? 0) / 1024)} KB ·{" "}
                      {a.duracion_segundos?.toFixed(1) ?? "—"} s
                    </p>
                  </div>
                  <Boton
                    variante="secundario"
                    onClick={() => setPorEliminar({ id: a.id, nombre: a.nombre_archivo })}
                  >
                    Eliminar
                  </Boton>
                </div>
                <div className="mt-3">
                  {a.estado === "READY" && (
                    <VistaActivo id={a.id} mime={a.tipo_mime} nombre={a.nombre_archivo} />
                  )}
                </div>
                {a.duracion_segundos && a.estado === "READY" && (
                  <details className="mt-3">
                    <summary className="cursor-pointer text-sm">Recortar</summary>
                    <Formulario
                      texto="Guardar recorte"
                      enviar={(d) =>
                        recortar.mutateAsync({
                          activo_id: a.id,
                          body: {
                            inicio_segundos: numero(d, "inicio"),
                            fin_segundos: numero(d, "fin"),
                            nombre_salida: valor(d, "nombre") || null,
                          },
                        })
                      }
                    >
                      <div className="grid grid-cols-2 gap-2">
                        <Campo
                          etiqueta="Inicio (s)"
                          name="inicio"
                          type="number"
                          step="0.01"
                          min="0"
                          defaultValue="0"
                          required
                        />
                        <Campo
                          etiqueta="Fin (s)"
                          name="fin"
                          type="number"
                          step="0.01"
                          min="0.01"
                          max={a.duracion_segundos}
                          defaultValue={a.duracion_segundos}
                          required
                        />
                      </div>
                      <Campo etiqueta="Nombre del recorte" name="nombre" />
                    </Formulario>
                  </details>
                )}
              </Panel>
            ))}
        </div>
        {q.data?.length === 0 && (
          <EstadoVacio
            icono={<FolderOpen size={26} aria-hidden="true" />}
            titulo="Todavía no hay archivos"
            descripcion="Sube tu primera canción, vídeo o foto en el formulario superior para empezar a producir."
          />
        )}
      </ResultadoConsulta>
      <DialogoConfirmacion
        abierto={Boolean(porEliminar)}
        titulo="Eliminar archivo"
        mensaje={`¿Quieres eliminar "${porEliminar?.nombre ?? ""}" de la biblioteca?`}
        detalles={["Si un proceso activo usa este archivo, el servidor bloqueará su eliminación."]}
        textoConfirmar="Eliminar archivo"
        ocupado={eliminar.isPending}
        alCancelar={() => setPorEliminar(null)}
        alConfirmar={async () => {
          if (!porEliminar) return;
          try {
            await eliminar.mutateAsync(porEliminar.id);
            toast.exito("Archivo eliminado", porEliminar.nombre);
          } catch (e) {
            const msg = mensajeParaUsuario(e);
            setError(msg);
            toast.error("No se pudo eliminar", msg);
          } finally {
            setPorEliminar(null);
          }
        }}
      />
    </section>
  );
}
