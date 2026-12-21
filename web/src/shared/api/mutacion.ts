import {
  useMutation,
  useQueryClient,
  type QueryClient,
  type QueryKey,
} from "@tanstack/react-query";

/**
 * Mutación estándar: al terminar, marca como desactualizadas las claves indicadas.
 * La recarga ocurre en segundo plano (no se espera): con la base remota cada consulta
 * puede tardar segundos y la pantalla no debe quedarse quieta mientras tanto.
 * `alExito` permite guardar en la caché lo que el backend ya devolvió (evita otra consulta).
 */
export function useMutacion<T, V>(
  accion: (valor: V) => Promise<T>,
  claves: QueryKey[] = [],
  alExito?: (datos: T, cache: QueryClient) => void,
) {
  const cache = useQueryClient();
  return useMutation({
    mutationFn: accion,
    onSuccess: (datos) => {
      alExito?.(datos, cache);
      void Promise.all(claves.map((queryKey) => cache.invalidateQueries({ queryKey })));
    },
  });
}
