/**
 * Token de acceso SOLO en memoria (nunca en localStorage): un script inyectado no puede leerlo.
 * Al recargar la página se recupera con la cookie httpOnly de renovación (ver cliente.ts).
 */
type Escucha = (token: string | null) => void;

let tokenActual: string | null = null;
const escuchas = new Set<Escucha>();

export const sesion = {
  obtenerToken(): string | null {
    return tokenActual;
  },
  establecerToken(token: string | null): void {
    tokenActual = token;
    escuchas.forEach((escucha) => escucha(token));
  },
  suscribir(escucha: Escucha): () => void {
    escuchas.add(escucha);
    return () => {
      escuchas.delete(escucha);
    };
  },
};
