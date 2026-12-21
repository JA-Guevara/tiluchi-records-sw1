import { useState } from "react";
import { ActivoSelector, VistaActivo } from "@/features/archivos";
import { useAprobar } from "@/features/procesos";
import { useGuion, useRegenerar } from "../api/videoclip";
import {
  Campo,
  Texto,
  Formulario,
  Selector,
  Panel,
  Boton,
  Aviso,
  valor,
  numero,
} from "@/shared/ui";
import type { Dto } from "@/shared/api/tipos";
import { mensajeParaUsuario } from "@/shared/api/errores";
type Escena = Dto<"EscenaEditadaEntrada">;
export function RevisionGuion({
  proyectoId,
  proceso,
}: {
  proyectoId: string;
  proceso: Dto<"ProcesoDetalleSalida">;
}) {
  const origen = Array.isArray(proceso.estado_intermedio.escenas)
    ? (proceso.estado_intermedio.escenas as Escena[])
    : [];
  const [escenas, setEscenas] = useState(origen);
  const [version, setVersion] = useState(0);
  const guion = useGuion(proyectoId, proceso.id);
  const regenerar = useRegenerar(proyectoId, proceso.id);
  const aprobar = useAprobar();
  const [error, setError] = useState("");
  const [guardar, setGuardar] = useState(true);
  function leerEscenas(d: FormData) {
    return escenas.map((e, i) => ({
      ...e,
      titulo: valor(d, "titulo" + i),
      descripcion: valor(d, "desc" + i),
      prompt_visual: valor(d, "prompt" + i),
      inicio_segundos: numero(d, "inicio" + i),
      fin_segundos: numero(d, "fin" + i),
      movimiento: valor(d, "mov" + i) as Escena["movimiento"],
      imagen_propia_activo_id: valor(d, "img" + i) || null,
    }));
  }
  if (proceso.tipo === "ANALYZE_AUDIO" && proceso.resultado)
    return (
      <pre className="whitespace-pre-wrap text-sm">
        {JSON.stringify(proceso.resultado, null, 2)}
      </pre>
    );
  if (proceso.tipo !== "PRODUCE_VIDEOCLIP" || proceso.estado !== "WAITING_USER") return null;
  const imagenes =
    proceso.estado_intermedio.etapa_revision === "imagenes" ||
    (proceso.estado_intermedio.guion_aprobado === true &&
      origen.some((e) => e.imagen_generada_activo_id));
  return (
    <div className="space-y-3">
      <h3 className="font-semibold">{imagenes ? "Revisar imágenes" : "Revisar guion y escenas"}</h3>
      {imagenes ? (
        <>
          <div className="grid md:grid-cols-2 gap-3">
            {origen.map((e, i) => (
              <Panel key={i}>
                <h4 className="font-semibold">{e.titulo}</h4>
                {e.imagen_generada_activo_id && (
                  <VistaActivo
                    key={e.imagen_generada_activo_id}
                    id={e.imagen_generada_activo_id}
                    mime="image/png"
                    nombre={e.titulo}
                  />
                )}
                <Formulario
                  texto="Regenerar imagen"
                  enviar={(d) =>
                    regenerar.mutateAsync({
                      indice: i,
                      body: {
                        prompt_visual: valor(d, "prompt"),
                        semilla: valor(d, "semilla") ? numero(d, "semilla") : null,
                        imagen_propia_activo_id: valor(d, "imagen") || null,
                      },
                    })
                  }
                >
                  <Texto etiqueta="Prompt visual" nombre="prompt" valor={e.prompt_visual} />
                  <Campo
                    etiqueta="Semilla"
                    name="semilla"
                    type="number"
                    defaultValue={e.semilla ?? ""}
                  />
                  <ActivoSelector
                    proyectoId={proyectoId}
                    nombre="imagen"
                    etiqueta="Sustituir por imagen propia"
                    requerido={false}
                    tipos={[
                      "STORYBOARD_SCENE_IMAGE",
                      "PROJECT_COVER_IMAGE",
                      "FACE_SWAP_SOURCE_IMAGE",
                    ]}
                  />
                </Formulario>
              </Panel>
            ))}
          </div>
          <Boton
            onClick={() =>
              void aprobar.mutateAsync(proceso.id).catch((e) => setError(mensajeParaUsuario(e)))
            }
          >
            Aprobar imágenes y animar
          </Boton>
        </>
      ) : (
        <Formulario
          texto={guardar ? "Guardar y continuar" : "Guardar borrador"}
          enviar={(d) =>
            guion.mutateAsync({
              aprobar_y_continuar: guardar,
              escenas: escenas.map((e, i) => ({
                ...e,
                titulo: valor(d, "titulo" + i),
                descripcion: valor(d, "desc" + i),
                prompt_visual: valor(d, "prompt" + i),
                inicio_segundos: numero(d, "inicio" + i),
                fin_segundos: numero(d, "fin" + i),
                movimiento: valor(d, "mov" + i) as Escena["movimiento"],
                imagen_propia_activo_id: valor(d, "img" + i) || null,
              })),
            })
          }
        >
          {escenas.map((e, i) => (
            <Panel key={version + "-" + i}>
              <Campo
                etiqueta={"Escena " + (i + 1)}
                name={"titulo" + i}
                defaultValue={e.titulo}
                required
              />
              <Texto etiqueta="Descripción" nombre={"desc" + i} valor={e.descripcion} />
              <Texto
                etiqueta="Prompt visual"
                nombre={"prompt" + i}
                valor={e.prompt_visual}
                requerido
              />
              <div className="grid grid-cols-2 gap-2">
                <Campo
                  etiqueta="Inicio (s)"
                  name={"inicio" + i}
                  type="number"
                  step=".1"
                  defaultValue={e.inicio_segundos}
                />
                <Campo
                  etiqueta="Fin (s)"
                  name={"fin" + i}
                  type="number"
                  step=".1"
                  defaultValue={e.fin_segundos}
                />
              </div>
              <Selector etiqueta="Movimiento" name={"mov" + i} defaultValue={e.movimiento}>
                <option value="zoom">Zoom</option>
                <option value="paneo">Paneo</option>
                <option value="svd">SVD</option>
              </Selector>
              <ActivoSelector
                proyectoId={proyectoId}
                nombre={"img" + i}
                etiqueta="Imagen propia (opcional)"
                tipos={["STORYBOARD_SCENE_IMAGE", "PROJECT_COVER_IMAGE", "FACE_SWAP_SOURCE_IMAGE"]}
                requerido={false}
                valor={e.imagen_propia_activo_id ?? undefined}
              />
              <Boton
                variante="peligro"
                disabled={escenas.length < 2}
                onClick={(ev) => {
                  const form = ev.currentTarget.form;
                  if (!form) return;
                  setEscenas(leerEscenas(new FormData(form)).filter((_, j) => j !== i));
                  setVersion((v) => v + 1);
                }}
              >
                Quitar escena
              </Boton>
            </Panel>
          ))}
          <Boton
            variante="secundario"
            onClick={(ev) => {
              const form = ev.currentTarget.form;
              if (!form) return;
              const actuales = leerEscenas(new FormData(form));
              setVersion((v) => v + 1);
              const inicio = actuales.at(-1)?.fin_segundos ?? 0;
              setEscenas([
                ...actuales,
                {
                  titulo: "Nueva escena",
                  descripcion: "",
                  prompt_visual: "",
                  inicio_segundos: inicio,
                  fin_segundos: inicio + 4,
                  movimiento: "zoom",
                },
              ]);
            }}
          >
            Agregar escena
          </Boton>
          <label className="block text-sm">
            <input
              type="checkbox"
              checked={guardar}
              onChange={(e) => setGuardar(e.target.checked)}
            />{" "}
            Aprobar y continuar
          </label>
        </Formulario>
      )}
      {error && <Aviso tono="error">{error}</Aviso>}
    </div>
  );
}
