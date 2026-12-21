import { useRef, useState, type DragEvent } from "react";
import { UploadCloud } from "lucide-react";
import { cn } from "@/shared/lib/clases";

/** MED-01: zona de arrastre accesible con respaldo de selector de archivo. */
export function ZonaArrastre({
  etiqueta = "Archivo",
  ayuda = "Arrastra tu audio, video o imagen aquí, o haz clic para elegir.",
  accept,
  archivo,
  alElegir,
}: {
  etiqueta?: string;
  ayuda?: string;
  accept?: string;
  archivo: File | null;
  alElegir: (archivo: File | null) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [arrastrando, setArrastrando] = useState(false);

  const alSoltar = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setArrastrando(false);
    const f = e.dataTransfer.files?.[0] ?? null;
    if (f) alElegir(f);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setArrastrando(true);
      }}
      onDragLeave={() => setArrastrando(false)}
      onDrop={alSoltar}
      className={cn(
        "rounded-2xl border-2 border-dashed p-5 text-center transition space-y-2",
        arrastrando
          ? "border-brand-500 bg-brand-50/70 dark:bg-brand-500/10"
          : "border-zinc-300 dark:border-zinc-700 bg-zinc-50/60 dark:bg-zinc-950/40",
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
          accept={accept}
          aria-label={etiqueta}
          onChange={(e) => alElegir(e.target.files?.[0] ?? null)}
          className="sr-only"
        />
      </label>
      <p className="text-xs text-zinc-500 dark:text-zinc-400">{ayuda}</p>
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        className="text-xs font-medium text-brand-600 dark:text-brand-400 hover:underline"
      >
        {archivo ? `Elegido: ${archivo.name} (cambiar)` : "Seleccionar archivo desde tu equipo"}
      </button>
    </div>
  );
}
