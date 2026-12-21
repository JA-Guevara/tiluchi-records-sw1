import { Link } from "react-router";
import { Cpu, Film, FolderOpen, Mic, PlayCircle, Sparkles, UserCheck } from "lucide-react";
import { useCola } from "@/features/procesos";
import { Encabezado, EstadoVacio, Insignia, Panel, ResultadoConsulta } from "@/shared/ui";
import { usePanel } from "../api/proyectos";

export function PaginaPanel() {
  const q = usePanel();
  const cola = useCola();
  const d = q.data;
  const ultimo = d?.proyectos_recientes[0];

  return (
    <section className="space-y-6">
      <div
        className="animate-aparecer rounded-2xl border border-brand-900 bg-zinc-950 text-white p-7 md:p-10 bg-cover bg-center space-y-5"
        style={{
          backgroundImage:
            "radial-gradient(ellipse at 15% 20%, rgba(16,185,129,.28), transparent 55%), linear-gradient(90deg, rgba(4,8,6,.92), rgba(4,8,6,.35)), url('/dashboard-studio-hero.webp')",
        }}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-2 max-w-xl">
            <h1 className="text-3xl md:text-4xl font-bold">Tu estudio, tus ideas.</h1>
            <p className="text-sm md:text-base text-zinc-200">
              Crea karaoke con vista previa, reemplaza rostros con consentimiento y produce
              videoclips guiados con IA.
            </p>
          </div>
          {cola.data && (
            <div
              className="rounded-xl border border-white/15 bg-black/45 backdrop-blur-xs px-3.5 py-2.5 text-xs space-y-1"
              aria-label="Estado del estudio e IA local"
            >
              <div className="flex items-center gap-2 font-medium">
                <Cpu size={14} className="text-brand-400" aria-hidden="true" />
                <span>
                  IA local:{" "}
                  {cola.data.ia_disponible
                    ? cola.data.gpu_ocupada
                      ? "Trabajando en GPU"
                      : "Lista"
                    : "Apagada"}
                </span>
              </div>
              <p className="text-zinc-300">En cola: {cola.data.pendientes}</p>
            </div>
          )}
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/proyectos"
            className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-5 py-2.5 text-sm font-semibold text-zinc-950 shadow-[0_0_28px_-6px] shadow-brand-500/70 transition hover:bg-brand-400"
          >
            <FolderOpen size={16} aria-hidden="true" /> Abrir proyectos
          </Link>
          <Link
            to="/asistente"
            className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-white/20"
          >
            <Sparkles size={16} aria-hidden="true" /> Asistente creativo
          </Link>
        </div>
      </div>

      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {d && (
          <>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              {[
                ["Proyectos", d.total_proyectos],
                ["Archivos", d.total_activos],
                ["En proceso", d.procesos_activos],
                ["Completados", d.procesos_completados],
              ].map(([titulo, v]) => (
                <Panel key={titulo}>
                  <p className="text-zinc-500 text-sm">{titulo}</p>
                  <p className="text-3xl font-semibold mt-1">{v}</p>
                </Panel>
              ))}
            </div>

            {/* PAN-02: Accesos rápidos directos al estudio creativo */}
            <div className="grid sm:grid-cols-3 gap-3">
              {[
                {
                  titulo: "Nuevo karaoke",
                  desc: "Separa voz e instrumental y diseña subtítulos en vivo.",
                  destino: ultimo ? `/proyectos/${ultimo.id}/karaoke` : "/proyectos?nuevo=1",
                  Icon: Mic,
                },
                {
                  titulo: "Nuevo videoclip",
                  desc: "Convierte tu canción en escenas, guion y montaje.",
                  destino: ultimo ? `/proyectos/${ultimo.id}/videoclip` : "/proyectos?nuevo=1",
                  Icon: Film,
                },
                {
                  titulo: "Reemplazo facial",
                  desc: "Analiza rostros y prueba vistas previas con consentimiento.",
                  destino: ultimo
                    ? `/proyectos/${ultimo.id}/reemplazo-facial`
                    : "/proyectos?nuevo=1",
                  Icon: UserCheck,
                },
              ].map(({ titulo, desc, destino, Icon }) => (
                <Link
                  key={titulo}
                  to={destino}
                  className="group rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900/70 p-4 hover:border-brand-500 transition space-y-1.5"
                >
                  <div className="flex items-center gap-2 text-brand-600 dark:text-brand-400">
                    <Icon size={18} aria-hidden="true" />
                    <h2 className="font-semibold text-zinc-900 dark:text-zinc-100 group-hover:text-brand-600 dark:group-hover:text-brand-400 transition">
                      {titulo}
                    </h2>
                  </div>
                  <p className="text-xs text-zinc-500 leading-relaxed">{desc}</p>
                </Link>
              ))}
            </div>

            {/* PAN-01: Continuar donde lo dejé */}
            {ultimo ? (
              <Panel className="border-brand-500/40 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <Insignia tono="marca">Continuar donde lo dejé</Insignia>
                    <h2 className="text-xl font-semibold mt-1.5">{ultimo.titulo}</h2>
                    <p className="text-sm text-zinc-500">
                      {ultimo.total_activos} archivo(s) · {ultimo.procesos_activos} proceso(s)
                      activo(s)
                    </p>
                  </div>
                  <Link
                    to={`/proyectos/${ultimo.id}/archivos`}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-brand-500 px-4 py-2 text-sm font-semibold text-zinc-950 hover:bg-brand-400 transition"
                  >
                    <PlayCircle size={16} aria-hidden="true" /> Abrir proyecto
                  </Link>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                  {[
                    {
                      a: `/proyectos/${ultimo.id}/karaoke`,
                      texto: "Nuevo karaoke",
                      Icon: Mic,
                    },
                    {
                      a: `/proyectos/${ultimo.id}/videoclip`,
                      texto: "Nuevo videoclip",
                      Icon: Film,
                    },
                    {
                      a: `/proyectos/${ultimo.id}/reemplazo-facial`,
                      texto: "Reemplazo facial",
                      Icon: UserCheck,
                    },
                    {
                      a: `/proyectos/${ultimo.id}/procesos`,
                      texto: "Ver procesos",
                      Icon: Cpu,
                    },
                  ].map(({ a, texto, Icon }) => (
                    <Link
                      key={a}
                      to={a}
                      className="flex items-center gap-2 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950/60 px-3.5 py-2.5 text-sm font-medium hover:border-brand-500 hover:text-brand-600 dark:hover:text-brand-400 transition"
                    >
                      <Icon size={16} aria-hidden="true" />
                      <span>{texto}</span>
                    </Link>
                  ))}
                </div>
              </Panel>
            ) : (
              <EstadoVacio
                icono={<FolderOpen size={28} aria-hidden="true" />}
                titulo="Empieza tu primera producción"
                descripcion="Crea un proyecto en pocos segundos y sube tu audio o video para probar karaoke, videoclip o reemplazo facial."
              />
            )}

            {d.proyectos_recientes.length > 0 && (
              <>
                <Encabezado titulo="Proyectos recientes" />
                <div className="grid md:grid-cols-2 gap-4">
                  {d.proyectos_recientes.map((p) => (
                    <Link to={"/proyectos/" + p.id} key={p.id}>
                      <Panel className="hover:border-brand-500/60 transition h-full">
                        <div className="flex items-start justify-between gap-2">
                          <h2 className="font-semibold">{p.titulo}</h2>
                          {p.procesos_activos > 0 && (
                            <Insignia tono="aviso">{p.procesos_activos} en curso</Insignia>
                          )}
                        </div>
                        <p className="text-sm text-zinc-500 mt-1">
                          {p.total_activos} archivos · {p.procesos_activos} procesos activos
                        </p>
                      </Panel>
                    </Link>
                  ))}
                </div>
              </>
            )}
          </>
        )}
      </ResultadoConsulta>
    </section>
  );
}
