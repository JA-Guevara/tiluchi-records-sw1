import { describe, expect, it } from "vitest";
import { obtenerPlantilla, PLANTILLAS_KARAOKE } from "./plantillas";

describe("plantillas de karaoke (KAR-03)", () => {
  it("expone las 3 plantillas visuales con colores y fuente válidos", () => {
    expect(PLANTILLAS_KARAOKE.map((p) => p.id)).toEqual(["clasico", "neon", "minimal"]);
    for (const p of PLANTILLAS_KARAOKE) {
      expect(p.estilo.color_primario).toMatch(/^#[0-9A-F]{6}$/i);
      expect(p.estilo.color_fondo).toMatch(/^#[0-9A-F]{6}$/i);
      expect(p.estilo.tamano_fuente).toBeGreaterThanOrEqual(16);
    }
  });

  it("resuelve por id y recurre a Clásico si el id no existe", () => {
    expect(obtenerPlantilla("neon").nombre).toBe("Neón");
    expect(obtenerPlantilla("desconocido").id).toBe("clasico");
  });
});
