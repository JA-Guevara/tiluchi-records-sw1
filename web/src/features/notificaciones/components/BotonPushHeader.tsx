import { BellOff, BellRing, LoaderCircle } from "lucide-react";
import { useToast } from "@/shared/ui";
import { mensajeParaUsuario } from "@/shared/api/errores";
import {
  useActivarPush,
  useDesactivarPush,
  useEnviarPrueba,
  useEstadoPush,
} from "../api/notificaciones";

/**
 * Botón rápido en la barra superior (equivalente al del diagramador): muestra el estado
 * push de un vistazo, activa el navegador y envía un aviso de prueba al instante.
 */
export function BotonPushHeader() {
  const estado = useEstadoPush();
  const activar = useActivarPush();
  const desactivar = useDesactivarPush();
  const prueba = useEnviarPrueba();
  const toast = useToast();

  const actual = estado.data ?? "no-soportado";
  const ocupado = estado.isPending || activar.isPending || desactivar.isPending || prueba.isPending;
  const noDisponible = actual === "no-soportado" || actual === "sin-servidor";

  const etiqueta =
    actual === "activo"
      ? "Notificaciones push activas (clic para desactivar)"
      : actual === "bloqueado"
        ? "Notificaciones push bloqueadas en este navegador"
        : actual === "inactivo"
          ? "Activar notificaciones push en este navegador"
          : actual === "sin-servidor"
            ? "Notificaciones push no configuradas en el servidor"
            : "Este navegador no admite notificaciones push";

  async function alternar() {
    if (ocupado || noDisponible) return;
    if (actual === "bloqueado") {
      toast.info(
        "Permiso bloqueado en el navegador",
        "Haz clic en el candado junto a la URL, permite Notificaciones y vuelve a intentarlo.",
      );
      return;
    }
    try {
      if (actual === "activo") {
        await desactivar.mutateAsync();
        toast.info("Notificaciones push desactivadas en este navegador.");
      } else {
        await activar.mutateAsync();
        await prueba.mutateAsync().catch(() => undefined);
        toast.exito(
          "Notificaciones push activadas",
          "Acabamos de enviarte un aviso de prueba al navegador.",
        );
      }
    } catch (e) {
      toast.error("No se pudo actualizar el push", mensajeParaUsuario(e));
    }
  }

  const Icono = ocupado ? LoaderCircle : actual === "activo" ? BellRing : BellOff;

  return (
    <button
      type="button"
      onClick={() => void alternar()}
      disabled={ocupado || noDisponible}
      aria-label={etiqueta}
      title={etiqueta}
      className={
        "inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-2 text-xs font-medium transition " +
        (actual === "activo"
          ? "border-brand-500/60 bg-brand-500/15 text-brand-700 dark:text-brand-300 hover:bg-brand-500/25"
          : actual === "bloqueado"
            ? "border-amber-500/50 bg-amber-500/10 text-amber-700 dark:text-amber-300"
            : "border-zinc-300 bg-white text-zinc-700 hover:border-brand-500 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200") +
        (ocupado || noDisponible ? " opacity-60 cursor-not-allowed" : "")
      }
    >
      <Icono size={16} className={ocupado ? "animate-spin" : ""} aria-hidden="true" />
      <span className="hidden lg:inline">
        {actual === "activo"
          ? "Push activo"
          : actual === "bloqueado"
            ? "Push bloqueado"
            : "Activar push"}
      </span>
    </button>
  );
}
