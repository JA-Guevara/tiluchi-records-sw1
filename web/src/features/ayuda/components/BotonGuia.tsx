import { useLocation } from "react-router";
import { Boton } from "@/shared/ui";
import { BookOpen } from "lucide-react";
const guias: Record<
  string,
  { element: string; popover: { title: string; description: string } }[]
> = {
  proyectos: [
    {
      element: "[data-tour='crear-proyecto']",
      popover: { title: "Crear proyecto", description: "Dale un nombre y guarda tu producción." },
    },
    {
      element: "[data-tour='buscar-proyectos']",
      popover: {
        title: "Organizar proyectos",
        description: "Busca, ordena o filtra tus resultados.",
      },
    },
  ],
  archivos: [
    {
      element: "[data-tour='subir-archivo']",
      popover: {
        title: "Subir archivo",
        description: "Selecciona su uso y el archivo multimedia.",
      },
    },
    {
      element: "[data-tour='biblioteca']",
      popover: {
        title: "Biblioteca",
        description: "Previsualiza, descarga o recorta tu material.",
      },
    },
  ],
  karaoke: [
    {
      element: "[data-tour='separar']",
      popover: {
        title: "Separar pistas",
        description: "Selecciona el audio original y la calidad.",
      },
    },
    {
      element: "[data-tour='crear-karaoke']",
      popover: { title: "Producir karaoke", description: "Personaliza fondo, letra y voz guía." },
    },
    {
      element: "[data-tour='grabar']",
      popover: {
        title: "Tu interpretación",
        description: "Selecciona la pista y graba tu voz o cámara.",
      },
    },
    {
      element: "[data-tour='proceso']",
      popover: {
        title: "Seguimiento",
        description: "Revisa la letra, controla el avance y descarga el resultado.",
      },
    },
  ],
  "reemplazo-facial": [
    {
      element: "[data-tour='consentimiento']",
      popover: {
        title: "Consentimiento",
        description: "Registra la autorización explícita de las personas involucradas.",
      },
    },
    {
      element: "[data-tour='rostros']",
      popover: {
        title: "Analizar rostros",
        description: "Detecta los rostros del vídeo, y selecciona el fotograma y la posición.",
      },
    },
    {
      element: "[data-tour='reemplazo']",
      popover: {
        title: "Vista previa y resultado",
        description: "Elige una foto autorizada y valida la vista previa.",
      },
    },
  ],
  videoclip: [
    {
      element: "[data-tour='analizar-audio']",
      popover: { title: "Analizar canción", description: "Elige el audio del proyecto." },
    },
    {
      element: "[data-tour='producir-video']",
      popover: {
        title: "Producción",
        description: "Describe la idea, el estilo, el formato y el movimiento.",
      },
    },
    {
      element: "[data-tour='proceso']",
      popover: {
        title: "Revisión de escenas",
        description: "Corrige el guion y aprueba las imágenes antes de animar.",
      },
    },
  ],
  procesos: [
    {
      element: "[data-tour='proceso']",
      popover: {
        title: "Control de procesos",
        description:
          "Consulta el avance y los resultados; cancela o reintenta cuando lo necesites.",
      },
    },
  ],
};
export function BotonGuia() {
  const ubicacion = useLocation();
  const ruta = ubicacion.pathname.split("/").filter(Boolean).at(-1) ?? "";
  return (
    <Boton
      variante="secundario"
      className="flex items-center gap-2"
      onClick={() => {
        void (async () => {
          const [{ driver }] = await Promise.all([
            import("driver.js"),
            import("driver.js/dist/driver.css"),
          ]);
          const pasos = (
            guias[ruta] ?? [
              {
                element: "nav[aria-label='Navegación principal']",
                popover: {
                  title: "Tu estudio",
                  description:
                    "Usa Proyectos para empezar, Asistente para tus ideas y Ayuda para el manual.",
                },
              },
              {
                element: "main",
                popover: {
                  title: "Área de trabajo",
                  description: "Aquí aparecen tus módulos, producción y resultados.",
                },
              },
            ]
          ).filter((p) => {
            const el = document.querySelector<HTMLElement>(p.element);
            return !!el && el.getClientRects().length > 0;
          });
          driver({
            showProgress: true,
            nextBtnText: "Siguiente",
            prevBtnText: "Anterior",
            doneBtnText: "Terminar",
            steps: pasos.length
              ? pasos
              : [
                  {
                    popover: {
                      title: "Guía",
                      description: "Abre uno de los módulos para ver sus instrucciones.",
                    },
                  },
                ],
          }).drive();
        })();
      }}
    >
      <BookOpen size={16} /> Guía
    </Boton>
  );
}
