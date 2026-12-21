import { driver } from "driver.js";
import "driver.js/dist/driver.css";
import { Link } from "react-router";
import { SECCIONES } from "../model/manual";
import { Encabezado, Panel, Boton } from "@/shared/ui";
export function PaginaAyuda() {
  function tour() {
    driver({
      showProgress: true,
      nextBtnText: "Siguiente",
      prevBtnText: "Anterior",
      doneBtnText: "Terminar",
      steps: [
        {
          element: "nav[aria-label='Navegación principal']",
          popover: {
            title: "Navegación",
            description: "Accede al panel, los proyectos y las herramientas.",
          },
        },
        {
          element: "a[href='/proyectos']",
          popover: {
            title: "Proyectos",
            description: "Crea tu producción y organiza sus archivos.",
          },
        },
        {
          element: "a[href='/asistente']",
          popover: {
            title: "Asistente",
            description: "Pide ideas, guiones y sugerencias de publicación.",
          },
        },
        {
          element: "main",
          popover: {
            title: "Manual",
            description: "Sigue los pasos de cada herramienta cuando lo necesites.",
          },
        },
      ],
    }).drive();
  }
  return (
    <section className="space-y-5">
      <Encabezado
        titulo="Ayuda y guía"
        descripcion="Aprende a utilizar cada estudio de TiluchiRecords."
        acciones={<Boton onClick={tour}>Recorrido interactivo</Boton>}
      />
      <div className="grid xl:grid-cols-2 gap-4">
        {SECCIONES.map((s) => (
          <Panel key={s.titulo}>
            <h2 className="text-lg font-semibold mb-3">{s.titulo}</h2>
            <ol className="list-decimal pl-5 space-y-2 text-sm">
              {s.pasos.map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ol>
            {"ruta" in s && (
              <Link className="inline-block mt-3 text-brand-600 text-sm" to={s.ruta}>
                Abrir módulo →
              </Link>
            )}
          </Panel>
        ))}
      </div>
    </section>
  );
}
