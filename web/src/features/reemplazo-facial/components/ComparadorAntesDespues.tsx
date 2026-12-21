import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { obtenerVista } from "@/features/archivos";
import { Esqueleto, Insignia } from "@/shared/ui";

/** FAC-04: comparador interactivo Antes / Después con deslizador accesible. */
export function ComparadorAntesDespues({
  antesActivoId,
  despuesActivoId,
}: {
  antesActivoId: string;
  despuesActivoId: string;
}) {
  const [corte, setCorte] = useState(50);
  const qAntes = useQuery({
    queryKey: ["vista-comp", antesActivoId],
    queryFn: () => obtenerVista(antesActivoId),
    enabled: Boolean(antesActivoId),
  });
  const qDespues = useQuery({
    queryKey: ["vista-comp", despuesActivoId],
    queryFn: () => obtenerVista(despuesActivoId),
    enabled: Boolean(despuesActivoId),
  });

  if (qAntes.isPending || qDespues.isPending) {
    return <Esqueleto className="h-56 w-full" />;
  }
  if (!qAntes.data || !qDespues.data) return null;

  return (
    <div className="space-y-2.5">
      <div className="flex items-center justify-between text-xs">
        <Insignia tono="neutro">Original (Antes)</Insignia>
        <Insignia tono="marca">Vista previa · Generado con IA (Después)</Insignia>
      </div>
      <div className="relative overflow-hidden rounded-2xl border border-zinc-300 dark:border-zinc-700 bg-zinc-950 aspect-video select-none">
        <img
          src={qAntes.data}
          alt="Fotograma original antes del reemplazo"
          className="absolute inset-0 h-full w-full object-contain"
        />
        <div
          className="absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - corte}% 0 0)` }}
        >
          <img
            src={qDespues.data}
            alt="Vista previa generada con IA después del reemplazo"
            className="h-full w-full object-contain"
          />
        </div>
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 w-0.5 bg-brand-400 shadow-[0_0_8px_#10b981]"
          style={{ left: `${corte}%` }}
        />
      </div>
      <label className="block space-y-1 text-xs text-zinc-500">
        <span>Desliza para comparar antes y después ({corte}%)</span>
        <input
          type="range"
          min={0}
          max={100}
          value={corte}
          aria-label="Comparador antes y después"
          onChange={(e) => setCorte(Number(e.target.value))}
          className="w-full accent-brand-500"
        />
      </label>
    </div>
  );
}
