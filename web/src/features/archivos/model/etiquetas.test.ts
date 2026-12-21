import { describe, expect, it } from "vitest";
import {
  etiquetaEstadoActivo,
  etiquetaTipoActivo,
  formatearDuracion,
  formatearTamano,
  sugerirTipoArchivo,
} from "./etiquetas";

describe("etiquetas y detección de archivos (MED-01, MED-04)", () => {
  it("detecta automáticamente audio, vídeo e imagen", () => {
    expect(sugerirTipoArchivo({ name: "cumbia.mp3", type: "audio/mpeg" })).toBe("ORIGINAL_AUDIO");
    expect(sugerirTipoArchivo({ name: "clip.mp4", type: "video/mp4" })).toBe("ORIGINAL_VIDEO");
    expect(sugerirTipoArchivo({ name: "rostro.png", type: "image/png" })).toBe(
      "FACE_SWAP_SOURCE_IMAGE",
    );
  });

  it("traduce tipos, estados, tamaño y duración a texto claro", () => {
    expect(etiquetaTipoActivo("ORIGINAL_AUDIO")).toBe("Canción / Audio");
    expect(etiquetaEstadoActivo("READY")).toEqual({ texto: "Listo", tono: "exito" });
    expect(formatearTamano(2_621_440)).toBe("2.5 MB");
    expect(formatearDuracion(185)).toBe("3:05");
  });
});
