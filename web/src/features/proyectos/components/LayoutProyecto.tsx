import { useState } from "react";
import { NavLink, Outlet, useParams, Link } from "react-router";
import { useProyecto, useEditarProyecto } from "../api/proyectos";
import { ActivoSelector, VistaActivo } from "@/features/archivos";
import { Panel, Campo, Texto, Formulario, Boton, ResultadoConsulta, valor } from "@/shared/ui";
const pestañas = [
  ["archivos", "Archivos"],
  ["karaoke", "Karaoke"],
  ["reemplazo-facial", "Reemplazo facial"],
  ["videoclip", "Videoclip"],
  ["procesos", "Procesos"],
];
export function LayoutProyecto() {
  const id = useParams().proyectoId ?? "";
  const q = useProyecto(id);
  const editar = useEditarProyecto(id);
  const [abierto, setAbierto] = useState(false);
  const p = q.data;
  return (
    <section className="space-y-5">
      <nav aria-label="Migas de pan" className="flex items-center gap-1.5 text-xs text-zinc-500">
        <Link to="/panel" className="hover:text-brand-500">
          Panel
        </Link>
        <span aria-hidden="true">/</span>
        <Link to="/proyectos" className="hover:text-brand-500">
          Proyectos
        </Link>
        {p && (
          <>
            <span aria-hidden="true">/</span>
            <span className="font-medium text-zinc-800 dark:text-zinc-200 truncate">
              {p.titulo}
            </span>
          </>
        )}
      </nav>
      <ResultadoConsulta pendiente={q.isPending} error={q.error}>
        {p && (
          <>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="text-3xl font-bold">{p.titulo}</h1>
                <p className="text-zinc-500">{p.descripcion}</p>
              </div>
              <Boton variante="secundario" onClick={() => setAbierto(!abierto)}>
                Editar proyecto
              </Boton>
            </div>
            {abierto && (
              <Panel>
                <Formulario
                  enviar={async (d) => {
                    await editar.mutateAsync({
                      titulo: valor(d, "titulo"),
                      descripcion: valor(d, "desc"),
                      portada_activo_id: valor(d, "portada") || null,
                    });
                    setAbierto(false);
                  }}
                >
                  <Campo etiqueta="Título" name="titulo" defaultValue={p.titulo} required />
                  <Texto etiqueta="Descripción" nombre="desc" valor={p.descripcion ?? ""} />
                  <ActivoSelector
                    proyectoId={id}
                    nombre="portada"
                    etiqueta="Portada"
                    tipos={["PROJECT_COVER_IMAGE"]}
                    requerido={false}
                    valor={p.portada_activo_id ?? undefined}
                  />
                  {p.portada_activo_id && (
                    <VistaActivo id={p.portada_activo_id} mime="image/png" nombre="Portada" />
                  )}
                </Formulario>
              </Panel>
            )}
            <nav
              className="flex gap-1 border-b border-zinc-200 dark:border-zinc-800 overflow-x-auto"
              aria-label="Secciones del proyecto"
            >
              {pestañas.map(([a, texto]) => (
                <NavLink
                  key={a}
                  to={"/proyectos/" + id + "/" + a}
                  className={({ isActive }) =>
                    "border-b-2 whitespace-nowrap px-3 py-3 text-sm " +
                    (isActive
                      ? "border-brand-600 text-brand-600 font-semibold"
                      : "border-transparent text-zinc-500")
                  }
                >
                  {texto}
                </NavLink>
              ))}
            </nav>
            <Outlet />
          </>
        )}
      </ResultadoConsulta>
    </section>
  );
}
