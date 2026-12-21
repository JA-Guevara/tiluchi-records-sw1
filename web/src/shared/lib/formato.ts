// Reciclado de la web anterior (shared/lib/format.ts), con nombres en español.

export function formatearFecha(valor: string): string {
  return new Intl.DateTimeFormat("es-BO", { dateStyle: "medium", timeStyle: "short" }).format(
    new Date(valor),
  );
}

export function formatearBytes(valor?: string | number | null): string {
  const bytes = Number(valor || 0);
  if (!bytes) return "0 B";
  const unidades = ["B", "KB", "MB", "GB"];
  const indice = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), unidades.length - 1);
  return `${(bytes / 1024 ** indice).toFixed(indice ? 1 : 0)} ${unidades[indice]}`;
}

export function formatearDuracion(segundos: number): string {
  const total = Math.max(0, Math.round(segundos));
  const minutos = Math.floor(total / 60);
  return `${minutos}:${String(total % 60).padStart(2, "0")}`;
}
