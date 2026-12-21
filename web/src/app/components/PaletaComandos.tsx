import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import {
  BookOpen,
  Film,
  FolderOpen,
  FolderPlus,
  LayoutDashboard,
  Mic,
  Search,
  Sparkles,
  User,
  UserCheck,
} from "lucide-react";
import { useProyectos } from "@/features/proyectos";
import { Dialogo } from "@/shared/ui";

interface OpcionComando {
  id: string;
  grupo: string;
  titulo: string;
  subtitulo?: string;
  ruta: string;
  Icon: typeof Search;
}

const ACCIONES_BASE: OpcionComando[] = [
  {
    id: "nuevo",
    grupo: "Acciones",
    titulo: "Crear nuevo proyecto",
    subtitulo: "Abre el diálogo de creación",
    ruta: "/proyectos?nuevo=1",
    Icon: FolderPlus,
  },
  { id: "panel", grupo: "Secciones", titulo: "Ir al Panel", ruta: "/panel", Icon: LayoutDashboard },
  {
    id: "proyectos",
    grupo: "Secciones",
    titulo: "Ver Proyectos",
    ruta: "/proyectos",
    Icon: FolderOpen,
  },
  {
    id: "asistente",
    grupo: "Secciones",
    titulo: "Asistente creativo",
    ruta: "/asistente",
    Icon: Sparkles,
  },
  {
    id: "perfil",
    grupo: "Secciones",
    titulo: "Mi perfil y notificaciones",
    ruta: "/perfil",
    Icon: User,
  },
  {
    id: "ayuda",
    grupo: "Secciones",
    titulo: "Ayuda y guía interactiva",
    ruta: "/ayuda",
    Icon: BookOpen,
  },
];

/** PAN-03: paleta de búsqueda global y navegación rápida (Ctrl+K / Cmd+K). */
export function PaletaComandos() {
  const navegar = useNavigate();
  const [abierto, setAbierto] = useState(false);
  const [consulta, setConsulta] = useState("");
  const [indice, setIndice] = useState(0);
  const proyectos = useProyectos({ pagina: 1 });

  useEffect(() => {
    const alTecla = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setAbierto((v) => !v);
        setConsulta("");
        setIndice(0);
      }
    };
    window.addEventListener("keydown", alTecla);
    return () => window.removeEventListener("keydown", alTecla);
  }, []);

  const opciones = useMemo(() => {
    const items: OpcionComando[] = [...ACCIONES_BASE];
    for (const p of proyectos.data?.items ?? []) {
      items.push(
        {
          id: `p-${p.id}`,
          grupo: "Proyectos",
          titulo: p.titulo,
          subtitulo: "Abrir archivos",
          ruta: `/proyectos/${p.id}/archivos`,
          Icon: FolderOpen,
        },
        {
          id: `k-${p.id}`,
          grupo: "Estudio",
          titulo: `Karaoke · ${p.titulo}`,
          ruta: `/proyectos/${p.id}/karaoke`,
          Icon: Mic,
        },
        {
          id: `v-${p.id}`,
          grupo: "Estudio",
          titulo: `Videoclip · ${p.titulo}`,
          ruta: `/proyectos/${p.id}/videoclip`,
          Icon: Film,
        },
        {
          id: `f-${p.id}`,
          grupo: "Estudio",
          titulo: `Reemplazo facial · ${p.titulo}`,
          ruta: `/proyectos/${p.id}/reemplazo-facial`,
          Icon: UserCheck,
        },
      );
    }
    const q = consulta.trim().toLowerCase();
    if (!q) return items.slice(0, 12);
    return items
      .filter((o) => `${o.titulo} ${o.subtitulo ?? ""} ${o.grupo}`.toLowerCase().includes(q))
      .slice(0, 12);
  }, [proyectos.data?.items, consulta]);

  const indiceSeguro = Math.min(indice, Math.max(0, opciones.length - 1));

  function elegir(op: OpcionComando) {
    setAbierto(false);
    setConsulta("");
    navegar(op.ruta);
  }

  return (
    <>
      <button
        type="button"
        onClick={() => {
          setAbierto(true);
          setConsulta("");
          setIndice(0);
        }}
        aria-label="Búsqueda rápida (Ctrl+K)"
        className="hidden sm:inline-flex items-center gap-2 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-100/80 dark:bg-zinc-900 px-3 py-1.5 text-xs text-zinc-600 dark:text-zinc-400 hover:border-brand-500 transition"
      >
        <Search size={14} aria-hidden="true" />
        <span>Buscar…</span>
        <kbd className="rounded bg-white dark:bg-zinc-800 px-1.5 py-0.5 text-[10px] font-mono border border-zinc-200 dark:border-zinc-700">
          Ctrl+K
        </kbd>
      </button>

      <Dialogo
        abierto={abierto}
        titulo="Búsqueda rápida"
        descripcion="Salta a cualquier proyecto, estudio o acción sin navegar menús."
        alCerrar={() => setAbierto(false)}
        ancho="md"
      >
        <div className="space-y-3">
          <input
            type="search"
            autoFocus
            value={consulta}
            onChange={(e) => {
              setConsulta(e.target.value);
              setIndice(0);
            }}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown") {
                e.preventDefault();
                setIndice((i) => Math.min(opciones.length - 1, i + 1));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setIndice((i) => Math.max(0, i - 1));
              } else if (e.key === "Enter" && opciones[indiceSeguro]) {
                e.preventDefault();
                elegir(opciones[indiceSeguro]);
              }
            }}
            placeholder="Escribe un proyecto, karaoke, videoclip, perfil…"
            aria-label="Filtrar comandos y proyectos"
            className="w-full rounded-xl border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3.5 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
          />

          <ul
            role="listbox"
            aria-label="Resultados rápidos"
            className="max-h-72 overflow-y-auto space-y-1"
          >
            {opciones.length === 0 ? (
              <li className="py-6 text-center text-xs text-zinc-500">
                Sin coincidencias para &ldquo;{consulta}&rdquo;.
              </li>
            ) : (
              opciones.map((op, i) => {
                const Icon = op.Icon;
                const activo = i === indiceSeguro;
                return (
                  <li key={op.id} role="option" aria-selected={activo}>
                    <button
                      type="button"
                      onClick={() => elegir(op)}
                      onMouseEnter={() => setIndice(i)}
                      className={
                        "w-full flex items-center justify-between gap-3 rounded-xl px-3 py-2 text-left text-sm transition " +
                        (activo
                          ? "bg-brand-500/15 text-brand-700 dark:text-brand-300 font-medium"
                          : "hover:bg-zinc-100 dark:hover:bg-zinc-800")
                      }
                    >
                      <span className="flex items-center gap-2.5 min-w-0">
                        <Icon size={15} className="shrink-0" aria-hidden="true" />
                        <span className="truncate">{op.titulo}</span>
                      </span>
                      <span className="text-[11px] text-zinc-400 shrink-0">{op.grupo}</span>
                    </button>
                  </li>
                );
              })
            )}
          </ul>
        </div>
      </Dialogo>
    </>
  );
}
