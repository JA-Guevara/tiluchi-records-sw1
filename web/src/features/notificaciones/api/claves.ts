// Todas cuelgan de ["notificaciones"]: procesos invalida esa raíz cuando un proceso cambia.
export const clavesNotificaciones = {
  todo: ["notificaciones"] as const,
  lista: () => ["notificaciones", "lista"] as const,
  cantidad: () => ["notificaciones", "cantidad"] as const,
  push: () => ["notificaciones", "push"] as const,
  preferencias: () => ["notificaciones", "preferencias"] as const,
  dispositivos: () => ["notificaciones", "dispositivos"] as const,
};
