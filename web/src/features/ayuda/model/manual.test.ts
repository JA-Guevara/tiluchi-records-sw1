import { describe, it, expect } from "vitest";
import { SECCIONES } from "./manual";
describe("manual", () => {
  it("cubre las herramientas principales con instrucciones", () => {
    expect(SECCIONES.length).toBeGreaterThanOrEqual(6);
    for (const s of SECCIONES) expect(s.pasos.length).toBeGreaterThan(2);
  });
});
