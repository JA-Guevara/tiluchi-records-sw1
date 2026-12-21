import { describe, it, expect } from "vitest";
import { activo, estadoTexto, tipoTexto } from "./estado";
describe("estado de procesos", () => {
  it("considera terminales completado, fallido y cancelado", () => {
    for (const e of ["COMPLETED", "FAILED", "CANCELLED"]) expect(activo(e)).toBe(false);
  });
  it("conserva revisiones y cola como activas", () => {
    for (const e of ["PENDING", "PROCESSING", "WAITING_USER"]) expect(activo(e)).toBe(true);
  });
  it("traduce estados y tipos sin ocultar valores nuevos", () => {
    expect(estadoTexto("WAITING_USER")).toBe("Requiere revisión");
    expect(tipoTexto("GENERATE_KARAOKE")).toBe("Karaoke");
    expect(estadoTexto("NUEVO")).toBe("NUEVO");
  });
});
