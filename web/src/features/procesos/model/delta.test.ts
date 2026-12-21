import { describe, it, expect } from "vitest";
import { fusionarDelta } from "./delta";
describe("avance parcial", () => {
  it("preserva el estado de revisión y la entrada", () => {
    const previo = {
      id: "a",
      progreso: 20,
      estado_intermedio: { segmentos: [{ texto: "hola" }] },
      entrada: { audio_activo_id: "x" },
    };
    expect(fusionarDelta(previo, { id: "a", progreso: 99 })).toEqual({ ...previo, progreso: 99 });
  });
  it("no mezcla procesos distintos", () => {
    const previo = { id: "a", progreso: 20 };
    expect(fusionarDelta(previo, { id: "b", progreso: 90 })).toBe(previo);
  });
});
