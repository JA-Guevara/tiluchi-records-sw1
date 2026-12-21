import { describe, expect, it } from "vitest";
import { ESTILOS_VIDEOCLIP, FORMATOS_VIDEOCLIP, MOVIMIENTOS_VIDEOCLIP } from "./estilos";

describe("catálogo visual de videoclip (VID-02, VID-05)", () => {
  it("incluye estilos con gradiente, los 3 formatos y movimientos sin jerga", () => {
    expect(ESTILOS_VIDEOCLIP.length).toBeGreaterThanOrEqual(7);
    for (const e of ESTILOS_VIDEOCLIP) {
      expect(e.gradiente).toContain("linear-gradient");
    }
    expect(FORMATOS_VIDEOCLIP.map((f) => f.id)).toEqual(["16:9", "9:16", "1:1"]);
    expect(MOVIMIENTOS_VIDEOCLIP.map((m) => m.id)).toEqual(["zoom", "paneo", "svd"]);
  });
});
