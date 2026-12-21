import type { EstiloKaraokeModelo } from "../model/plantillas";

/** KAR-03: vista previa en vivo del estilo de subtítulos antes de gastar GPU. */
export function VistaPreviaKaraoke({ estilo }: { estilo: EstiloKaraokeModelo }) {
  const alineacion =
    estilo.posicion === "superior"
      ? "items-start pt-5"
      : estilo.posicion === "centro"
        ? "items-center"
        : "items-end pb-5";
  const escala = Math.max(14, Math.min(28, Math.round(estilo.tamano_fuente * 0.48)));
  const sombra = `0 2px 4px ${estilo.color_contorno}, 1px 0 0 ${estilo.color_contorno}, -1px 0 0 ${estilo.color_contorno}, 0 1px 0 ${estilo.color_contorno}, 0 -1px 0 ${estilo.color_contorno}`;

  return (
    <div
      aria-label="Vista previa en vivo del karaoke"
      className={`relative aspect-video w-full overflow-hidden rounded-2xl border border-zinc-700/80 flex justify-center px-6 text-center select-none ${alineacion}`}
      style={{
        backgroundColor: estilo.color_fondo,
        backgroundImage:
          estilo.tipo_fondo === "color"
            ? "radial-gradient(circle at 20% 20%, rgba(255,255,255,0.08), transparent 55%)"
            : "linear-gradient(135deg, rgba(16,185,129,0.22), rgba(15,23,42,0.92))",
      }}
    >
      {estilo.cuenta_regresiva && (
        <span className="absolute top-3 left-3 rounded-full bg-black/50 px-2.5 py-0.5 text-[11px] font-semibold text-white">
          3 · 2 · 1
        </span>
      )}
      <span className="absolute top-3 right-3 rounded-full bg-black/45 px-2.5 py-0.5 text-[10px] text-zinc-300">
        Vista previa · 16:9
      </span>
      <div
        className="space-y-1 max-w-full"
        style={{
          fontFamily: `${estilo.fuente}, system-ui, sans-serif`,
          fontSize: `${escala}px`,
          lineHeight: 1.25,
          textShadow: sombra,
        }}
      >
        <p className="font-bold tracking-wide">
          <span style={{ color: estilo.color_primario }}>
            {estilo.resaltado_por_palabra ? "Canta con" : "Canta con el corazón"}
          </span>{" "}
          {estilo.resaltado_por_palabra && (
            <span style={{ color: estilo.color_secundario }}>el corazón</span>
          )}
        </p>
        <p
          className="font-semibold opacity-85"
          style={{ color: estilo.color_secundario, fontSize: `${Math.round(escala * 0.78)}px` }}
        >
          en tu estudio TiluchiRecords
        </p>
        {estilo.mostrar_traduccion && (
          <p className="text-xs text-zinc-300 italic pt-0.5">
            (Sing from the heart in your TiluchiRecords studio)
          </p>
        )}
      </div>
    </div>
  );
}
