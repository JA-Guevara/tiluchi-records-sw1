import { useRef, useState, type DragEvent } from "react";
import { UploadCloud } from "lucide-react";
import { cn } from "@/shared/lib/clases";

/** MED-01: zona de arrastre accesible con soporte de uno o varios archivos. */
export function ZonaArrastre({
  etiqueta = "Archivo",
  ayuda = "Arrastra tu audio, video o imagen aquí, o haz clic para elegir.",
  accept,
  multiple = false,
  archivo,
  cantidadEnCola = 0,
  alElegir,
  alElegirVarios,
}: {
  etiqueta?: string;
  ayuda?: string;
  accept?: string;
  multiple?: boolean;
  archivo?: File | null;
  cantidadEnCola?: number;
  alElegir?: (archivo: File | null) => void;
  alElegirVarios?: (archivos: File[]) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [arrastrando, setArrastrando] = useState(false);

  const notificar = (lista: FileList | null) => {
    const items = lista ? Array.from(lista) : [];
    if (items.length === 0) return;
    if (alElegirVarios) alElegirVarios(items);
    if (alElegir) alElegir(items[0] ?? null);
  };

  const alSoltar = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setArrastrando(false);
    notificar(e.dataTransfer.files);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setArrastrando(true);
      }}
      onDragLeave={() => setArrastrando(false)}
      onDrop={alSoltar}
      onClick={(e) => {
        if ((e.target as HTMLElement).closest("label,input,button")) return;
        inputRef.current?.click();
      }}
      className={cn(
        "rounded-2xl border-2 border-dashed p-5 text-center transition space-y-2 cursor-pointer",
        arrastrando
          ? "border-brand-500 bg-brand-50/70 dark:bg-brand-500/10"
          : "border-zinc-300 dark:border-zinc-700 bg-zinc-50/60 dark:bg-zinc-950/40 hover:border-brand-500/60",
      )}
    >
      <UploadCloud
        size={26}
        className="mx-auto text-brand-600 dark:text-brand-400"
        aria-hidden="true"
      />
      <label className="block text-sm font-medium cursor-pointer text-zinc-800 dark:text-zinc-200">
        <span>{etiqueta}</span>
        <input
          ref={inputRef}
          type="file"
          multiple={multiple}
          accept={accept}
          aria-label={etiqueta}
          onChange={(e) => {
            notificar(e.target.files);
            e.target.value = "";
          }}
          className="sr-only"
        />
      </label>
      <p className="text-xs text-zinc-500 dark:text-zinc-400">{ayuda}</p>
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        className="text-xs font-medium text-brand-600 dark:text-brand-400 hover:underline"
      >
        {cantidadEnCola > 0
          ? `Agregar más archivos (${cantidadEnCola} en cola)`
          : archivo
            ? `Elegido: ${archivo.name} (cambiar)`
            : multiple
              ? "Seleccionar uno o varios archivos desde tu equipo"
              : "Seleccionar archivo desde tu equipo"}
      </button>
    </div>
  );
}
