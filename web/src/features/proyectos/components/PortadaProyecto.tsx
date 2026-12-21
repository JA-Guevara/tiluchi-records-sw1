import { useQuery } from "@tanstack/react-query";
import { obtenerVista } from "@/features/archivos";
import { Music } from "lucide-react";
export function PortadaProyecto({
  id,
  titulo,
  compacta = false,
}: {
  id?: string | null;
  titulo: string;
  compacta?: boolean;
}) {
  const q = useQuery({
    queryKey: ["portada", id],
    queryFn: () => obtenerVista(id!),
    enabled: !!id,
    staleTime: 0,
  });
  return (
    <div
      className={
        (compacta ? "h-20 w-24 shrink-0" : "h-36 w-full") +
        " rounded-lg overflow-hidden bg-linear-to-br from-brand-900 via-zinc-900 to-zinc-700 flex items-center justify-center text-white/60"
      }
    >
      {q.data ? (
        <img src={q.data} alt={"Portada de " + titulo} className="w-full h-full object-cover" />
      ) : (
        <Music size={compacta ? 28 : 40} />
      )}
    </div>
  );
}
