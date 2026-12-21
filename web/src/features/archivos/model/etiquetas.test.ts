import { describe, expect, it } from "vitest";
import {
  agruparEnAlbumes,
  categoriaActivo,
  claveBaseCancion,
  esIntermedioIA,
  etiquetaEstadoActivo,
  etiquetaTipoActivo,
  formatearDuracion,
  formatearTamano,
  sugerirTipoArchivo,
} from "./etiquetas";

describe("etiquetas, detección y agrupación en álbumes (MED-01, MED-04)", () => {
  it("detecta automáticamente audio, vídeo e imagen", () => {
    expect(sugerirTipoArchivo({ name: "cumbia.mp3", type: "audio/mpeg" })).toBe("ORIGINAL_AUDIO");
    expect(sugerirTipoArchivo({ name: "clip.mp4", type: "video/mp4" })).toBe("ORIGINAL_VIDEO");
    expect(sugerirTipoArchivo({ name: "rostro.png", type: "image/png" })).toBe(
      "FACE_SWAP_SOURCE_IMAGE",
    );
  });

  it("traduce tipos, estados, tamaño, duración e intermedios IA a texto claro", () => {
    expect(etiquetaTipoActivo("ORIGINAL_AUDIO")).toBe("Canción / Audio");
    expect(etiquetaTipoActivo("VIDEO_CLIP")).toBe("Clip de escena");
    expect(etiquetaTipoActivo("FACE_SWAP_PREVIEW_IMAGE")).toBe("Vista previa facial");
    expect(etiquetaEstadoActivo("READY")).toEqual({ texto: "Listo", tono: "exito" });
    expect(formatearTamano(2_621_440)).toBe("2.5 MB");
    expect(formatearDuracion(185)).toBe("3:05");
    expect(categoriaActivo("video/mp4")).toBe("video");
    expect(esIntermedioIA("VIDEO_CLIP", "GENERATED")).toBe(true);
    expect(esIntermedioIA("FINAL_VIDEOCLIP", "GENERATED")).toBe(false);
  });

  it("agrupa karaoke, instrumental, voz y vídeo original en un solo álbum destacando la entrega final", () => {
    expect(claveBaseCancion("Pa_l_Tapia_-_Ay_Pero__karaoke.mp4")).toBe(
      claveBaseCancion("Pa_l_Tapia_-_Ay_Pero_.mp4"),
    );

    const albumes = agruparEnAlbumes([
      {
        id: "v1",
        tipo: "ORIGINAL_VIDEO",
        origen: "UPLOADED",
        nombre_archivo: "Pa_l_Tapia_-_Ay_Pero_.mp4",
        creado_en: "2026-12-21T10:00:00Z",
      },
      {
        id: "k1",
        tipo: "KARAOKE_VIDEO",
        origen: "GENERATED",
        nombre_archivo: "Pa_l_Tapia_-_Ay_Pero__karaoke.mp4",
        creado_en: "2026-12-21T10:05:00Z",
      },
      {
        id: "i1",
        tipo: "INSTRUMENTAL_STEM",
        origen: "GENERATED",
        nombre_archivo: "Pa_l_Tapia_-_Ay_Pero__instrumental.wav",
        creado_en: "2026-12-21T10:02:00Z",
      },
      {
        id: "s1",
        tipo: "ORIGINAL_AUDIO",
        origen: "UPLOADED",
        nombre_archivo: "muestra_demo.wav",
        creado_en: "2026-12-21T09:00:00Z",
      },
    ]);

    expect(albumes).toHaveLength(2);
    expect(albumes[0].principal.id).toBe("k1");
    expect(albumes[0].seguimiento.map((x) => x.id)).toEqual(["v1", "i1"]);
    expect(albumes[1].principal.id).toBe("s1");
    expect(albumes[1].seguimiento).toEqual([]);
  });
});
