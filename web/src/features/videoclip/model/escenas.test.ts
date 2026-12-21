import { describe, it, expect } from "vitest";
import { distribuirEscenas } from "./escenas";
describe("escenas del asistente", () => {
  const idea = {
    titulo: "Una escena",
    descripcion: "Descripción",
    prompt_visual: "Una ciudad",
    movimiento: "paneo",
  };
  it("usa la duración real y reparte sin saltos", () => {
    const e = distribuirEscenas([idea, idea], 18);
    expect(e?.map((x) => [x.inicio_segundos, x.fin_segundos])).toEqual([
      [0, 9],
      [9, 18],
    ]);
  });
  it("no inventa una duración", () => expect(distribuirEscenas([idea], 0)).toBeNull());
});
