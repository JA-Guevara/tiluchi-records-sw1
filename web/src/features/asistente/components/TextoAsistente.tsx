import type { ReactNode } from "react";

const RE_BLOQUE_ACCIONES = /```acciones[\s\S]*?(?:```|$)/gi;
const RE_INLINE = /(\*\*[^*]+\*\*|`[^`]+`)/g;

/** Quita defensivamente bloques técnicos ```acciones y renderiza formato ligero sin HTML crudo. */
export function limpiarTextoAsistente(texto: string): string {
  return texto.replace(RE_BLOQUE_ACCIONES, "").trim();
}

function renderInline(linea: string, prefijo: string): ReactNode[] {
  return linea.split(RE_INLINE).map((parte, i) => {
    if (parte.startsWith("**") && parte.endsWith("**") && parte.length > 4) {
      return (
        <strong key={`${prefijo}-b-${i}`} className="font-semibold">
          {parte.slice(2, -2)}
        </strong>
      );
    }
    if (parte.startsWith("`") && parte.endsWith("`") && parte.length > 2) {
      return (
        <code
          key={`${prefijo}-c-${i}`}
          className="rounded bg-black/10 dark:bg-white/10 px-1 py-0.5 text-[0.85em] font-mono"
        >
          {parte.slice(1, -1)}
        </code>
      );
    }
    return parte;
  });
}

export function TextoAsistente({ texto }: { texto: string }) {
  const limpio = limpiarTextoAsistente(texto);
  if (!limpio) return null;

  const lineas = limpio.split(/\r?\n/);
  const bloques: ReactNode[] = [];
  let listaActual: { tipo: "ul" | "ol"; items: string[] } | null = null;

  const cerrarLista = (clave: string) => {
    if (!listaActual) return;
    if (listaActual.tipo === "ul") {
      bloques.push(
        <ul key={clave} className="list-disc pl-4 space-y-1">
          {listaActual.items.map((item, j) => (
            <li key={j}>{renderInline(item, `${clave}-${j}`)}</li>
          ))}
        </ul>,
      );
    } else {
      bloques.push(
        <ol key={clave} className="list-decimal pl-4 space-y-1">
          {listaActual.items.map((item, j) => (
            <li key={j}>{renderInline(item, `${clave}-${j}`)}</li>
          ))}
        </ol>,
      );
    }
    listaActual = null;
  };

  lineas.forEach((raw, idx) => {
    const linea = raw.trim();
    if (!linea) {
      cerrarLista(`l-${idx}`);
      return;
    }
    const bullet = linea.match(/^[-*•]\s+(.*)$/);
    if (bullet) {
      if (listaActual?.tipo !== "ul") {
        cerrarLista(`l-${idx}`);
        listaActual = { tipo: "ul", items: [] };
      }
      listaActual.items.push(bullet[1]);
      return;
    }
    const num = linea.match(/^\d+[.)]\s+(.*)$/);
    if (num) {
      if (listaActual?.tipo !== "ol") {
        cerrarLista(`l-${idx}`);
        listaActual = { tipo: "ol", items: [] };
      }
      listaActual.items.push(num[1]);
      return;
    }
    cerrarLista(`l-${idx}`);
    bloques.push(
      <p key={`p-${idx}`} className="leading-relaxed">
        {renderInline(linea, `p-${idx}`)}
      </p>,
    );
  });
  cerrarLista("l-fin");

  return <div className="space-y-1.5 whitespace-normal">{bloques}</div>;
}
