import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router";
import { useProyectos } from "@/features/proyectos";
import {
  useConversaciones,
  useConversacion,
  useBorrarConversacion,
  useIdeas,
  usePublicacion,
  conversar,
} from "../api/asistente";
import {
  Encabezado,
  Panel,
  Formulario,
  Selector,
  Campo,
  Texto,
  Boton,
  Aviso,
  valor,
  numero,
  ResultadoConsulta,
  DialogoConfirmacion,
  useToast,
} from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import { TextoAsistente } from "../components/TextoAsistente";
export function PaginaAsistente() {
  const [proyecto, setProyecto] = useState("");
  const [conv, setConv] = useState("");
  const [porBorrarConv, setPorBorrarConv] = useState<{ id: string; titulo: string } | null>(null);
  const toast = useToast();
  const [borrador, setBorrador] = useState("");
  const [respuesta, setRespuesta] = useState("");
  const [pregunta, setPregunta] = useState("");
  const [proveedor, setProveedor] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState("");
  const abort = useRef<AbortController | null>(null);
  const cache = useQueryClient();
  const proyectos = useProyectos({});
  const conversaciones = useConversaciones(proyecto);
  const historial = useConversacion(conv);
  const borrar = useBorrarConversacion();
  const ideas = useIdeas(proyecto);
  const publicacion = usePublicacion(proyecto);
  useEffect(() => () => abort.current?.abort(), []);
  async function enviar() {
    if (!borrador.trim()) return;
    const mensaje = borrador.trim();
    setBorrador("");
    setPregunta(mensaje);
    setRespuesta("");
    setError("");
    setOcupado(true);
    abort.current = new AbortController();
    let nueva = conv;
    try {
      await conversar(
        { mensaje, proyecto_id: proyecto || null, conversacion_id: conv || null, stream: true },
        abort.current.signal,
        (fragmento) => setRespuesta((s) => s + fragmento),
        (id, prov) => {
          nueva = id;
          setProveedor(prov);
        },
        undefined,
        (id, prov) => {
          nueva = id;
          setProveedor(prov);
        },
      );
      setConv(nueva);
      await cache.invalidateQueries({ queryKey: ["conversacion", nueva] });
      await cache.invalidateQueries({ queryKey: ["conversaciones", proyecto] });
      setPregunta("");
      setRespuesta("");
    } catch (e) {
      if (!abort.current.signal.aborted) setError(mensajeParaUsuario(e));
    } finally {
      setOcupado(false);
    }
  }
  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Asistente creativo"
        descripcion="Conversa con la IA sobre tus producciones, desarrolla guiones y prepara publicaciones."
      />
      <Panel>
        <Selector
          etiqueta="Proyecto de contexto"
          value={proyecto}
          disabled={ocupado}
          onChange={(e) => {
            setProyecto(e.target.value);
            setConv("");
            setPregunta("");
            setRespuesta("");
            ideas.reset();
            publicacion.reset();
          }}
        >
          <option value="">Conversación general</option>
          {proyectos.data?.items.map((p) => (
            <option key={p.id} value={p.id}>
              {p.titulo}
            </option>
          ))}
        </Selector>
      </Panel>
      <div className="grid lg:grid-cols-[240px_1fr] gap-4">
        <Panel className="space-y-3">
          <Boton
            disabled={ocupado}
            onClick={() => {
              setConv("");
              setRespuesta("");
              setPregunta("");
            }}
          >
            Nueva conversación
          </Boton>
          <h2 className="font-semibold">Historial</h2>
          {proyecto && (
            <ResultadoConsulta pendiente={conversaciones.isPending} error={conversaciones.error}>
              {conversaciones.data?.map((c) => (
                <div className="flex gap-2 items-center" key={c.id}>
                  <button
                    className="flex-1 text-left text-sm hover:text-brand-600"
                    disabled={ocupado}
                    onClick={() => {
                      setConv(c.id);
                      setRespuesta("");
                      setPregunta("");
                    }}
                  >
                    {c.titulo}
                  </button>
                  <button
                    className="text-red-600 text-xs"
                    disabled={ocupado}
                    onClick={() => setPorBorrarConv({ id: c.id, titulo: c.titulo })}
                  >
                    Eliminar
                  </button>
                </div>
              ))}
            </ResultadoConsulta>
          )}
        </Panel>
        <Panel className="space-y-4">
          <div className="min-h-56 max-h-[60vh] overflow-auto space-y-3" aria-live="polite">
            {conv && (
              <ResultadoConsulta pendiente={historial.isPending} error={historial.error}>
                {historial.data?.mensajes.map((m) => (
                  <div
                    key={m.id}
                    className={
                      "rounded-lg p-3 whitespace-pre-wrap " +
                      (m.rol.toLowerCase() === "user"
                        ? "bg-brand-50 dark:bg-brand-900 ml-8"
                        : "bg-zinc-100 dark:bg-zinc-800 mr-8")
                    }
                  >
                    <p className="text-xs text-zinc-500 mb-1">
                      {m.rol} {m.proveedor && "· " + m.proveedor}
                    </p>
                    {m.rol.toLowerCase() === "user" ? (
                      m.contenido
                    ) : (
                      <TextoAsistente texto={m.contenido} />
                    )}
                  </div>
                ))}
              </ResultadoConsulta>
            )}
            {pregunta && (
              <div className="ml-8 bg-brand-50 dark:bg-brand-900 p-3 rounded-lg">{pregunta}</div>
            )}
            {(ocupado || respuesta) && (
              <div className="mr-8 bg-zinc-100 dark:bg-zinc-800 p-3 rounded-lg whitespace-pre-wrap">
                <p className="text-xs text-zinc-500 mb-1">
                  {proveedor === "respaldo" ? "Guía local de respaldo" : proveedor}
                </p>
                {respuesta ? <TextoAsistente texto={respuesta} /> : "Preparando respuesta..."}
              </div>
            )}
          </div>
          {error && <Aviso tono="error">{error}</Aviso>}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void enviar();
            }}
            className="space-y-2"
          >
            <Campo
              etiqueta="Tu mensaje"
              value={borrador}
              onChange={(e) => setBorrador(e.target.value)}
              required
            />
            <div className="flex gap-2">
              <Boton type="submit" disabled={ocupado || !borrador.trim()}>
                Enviar
              </Boton>
              {ocupado && (
                <Boton variante="secundario" onClick={() => abort.current?.abort()}>
                  Detener
                </Boton>
              )}
            </div>
          </form>
        </Panel>
      </div>
      {proyecto && (
        <div className="grid xl:grid-cols-2 gap-4">
          <Panel>
            <h2 className="font-semibold mb-3">Ideas de guion</h2>
            <Formulario
              texto="Proponer escenas"
              enviar={(d) =>
                ideas.mutateAsync({
                  tematica: valor(d, "tema"),
                  estilo_visual: valor(d, "estilo"),
                  cantidad_escenas: numero(d, "cantidad"),
                })
              }
            >
              <Texto etiqueta="Temática" nombre="tema" requerido />
              <Campo etiqueta="Estilo visual" name="estilo" defaultValue="cinematografico" />
              <Campo
                etiqueta="Cantidad de escenas"
                name="cantidad"
                type="number"
                min="1"
                max="12"
                defaultValue="4"
              />
            </Formulario>
            {ideas.data && (
              <div className="mt-4 space-y-3">
                <p className="text-xs text-zinc-500">Proveedor: {ideas.data.proveedor}</p>
                {ideas.data.escenas.map((e, i) => (
                  <div key={i} className="border-t pt-2">
                    <h3 className="font-semibold">{e.titulo}</h3>
                    <p>{e.descripcion}</p>
                    <p className="text-sm text-zinc-500">{e.prompt_visual}</p>
                  </div>
                ))}
                <Link
                  to={"/proyectos/" + proyecto + "/videoclip"}
                  state={{ ideas: ideas.data.escenas }}
                  className="inline-block text-brand-600"
                >
                  Usar ideas en videoclip →
                </Link>
              </div>
            )}
          </Panel>
          <Panel>
            <h2 className="font-semibold mb-3">Publicación para redes</h2>
            <Formulario
              texto="Crear publicación"
              enviar={(d) =>
                publicacion.mutateAsync({
                  plataforma: valor(d, "plataforma"),
                  genero_musical: valor(d, "genero") || null,
                  notas: valor(d, "notas") || null,
                })
              }
            >
              <Selector etiqueta="Plataforma" name="plataforma">
                <option value="youtube">YouTube</option>
                <option value="instagram">Instagram</option>
                <option value="tiktok">TikTok</option>
              </Selector>
              <Campo etiqueta="Género musical" name="genero" />
              <Texto etiqueta="Notas" nombre="notas" />
            </Formulario>
            {publicacion.data && (
              <div className="mt-4 space-y-2">
                <h3 className="font-semibold">{publicacion.data.titulo}</h3>
                <p className="whitespace-pre-wrap">{publicacion.data.descripcion}</p>
                <p>{publicacion.data.etiquetas.join(" ")}</p>
                <Boton
                  variante="secundario"
                  onClick={() =>
                    void navigator.clipboard
                      .writeText(
                        publicacion.data!.titulo +
                          "\n" +
                          publicacion.data!.descripcion +
                          "\n" +
                          publicacion.data!.etiquetas.join(" "),
                      )
                      .catch((e) => setError(mensajeParaUsuario(e)))
                  }
                >
                  Copiar publicación
                </Boton>
              </div>
            )}
          </Panel>
        </div>
      )}
      <DialogoConfirmacion
        abierto={Boolean(porBorrarConv)}
        titulo="Eliminar conversación"
        mensaje={`¿Quieres borrar "${porBorrarConv?.titulo ?? ""}" del historial?`}
        textoConfirmar="Eliminar conversación"
        ocupado={borrar.isPending}
        alCancelar={() => setPorBorrarConv(null)}
        alConfirmar={async () => {
          if (!porBorrarConv) return;
          try {
            await borrar.mutateAsync(porBorrarConv.id);
            if (conv === porBorrarConv.id) setConv("");
            toast.exito("Conversación eliminada");
          } catch (e) {
            setError(mensajeParaUsuario(e));
          } finally {
            setPorBorrarConv(null);
          }
        }}
      />
    </section>
  );
}
