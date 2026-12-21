/** Los eventos SSE de FastAPI solo llevan campos de avance. */
export function fusionarDelta<T extends { id: string }>(
  actual: T | undefined,
  cambios: Partial<T>,
): T | undefined {
  if (!actual || (cambios.id && cambios.id !== actual.id)) return actual;
  return { ...actual, ...cambios };
}
