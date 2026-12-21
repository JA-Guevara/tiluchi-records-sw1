export type IdeaEscena = {
  titulo: string;
  descripcion: string;
  prompt_visual: string;
  movimiento: string;
};
export function distribuirEscenas(ideas: IdeaEscena[], duracion: number) {
  if (!Number.isFinite(duracion) || duracion <= 0 || !ideas.length) return null;
  return ideas.map((e, i) => ({
    titulo: e.titulo,
    descripcion: e.descripcion,
    prompt_visual: e.prompt_visual,
    inicio_segundos: (duracion * i) / ideas.length,
    fin_segundos: (duracion * (i + 1)) / ideas.length,
    movimiento:
      e.movimiento === "paneo"
        ? ("paneo" as const)
        : e.movimiento === "svd"
          ? ("svd" as const)
          : ("zoom" as const),
  }));
}
