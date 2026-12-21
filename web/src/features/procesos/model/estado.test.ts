import { describe, it, expect } from "vitest";
import { activo, clasificarResultadosProceso, estadoTexto, etapaTexto, tipoTexto } from "./estado";

describe("estado de procesos", () => {
  it("considera terminales completado, fallido y cancelado", () => {
    for (const e of ["COMPLETED", "FAILED", "CANCELLED"]) expect(activo(e)).toBe(false);
  });
  it("conserva revisiones y cola como activas", () => {
    for (const e of ["PENDING", "PROCESSING", "WAITING_USER"]) expect(activo(e)).toBe(true);
  });
  it("traduce estados, tipos y etapas a español claro", () => {
    expect(estadoTexto("WAITING_USER")).toBe("Requiere revisión");
    expect(tipoTexto("GENERATE_KARAOKE")).toBe("Karaoke");
    expect(estadoTexto("NUEVO")).toBe("NUEVO");
    expect(etapaTexto("componer_videoclip")).toBe("Montaje final");
    expect(etapaTexto("analizar_audio")).toBe("Análisis musical");
  });
  it("separa el resultado principal de los intermedios según el módulo", () => {
    const items = [
      {
        id: "1",
        tipo: "STORYBOARD_SCENE_IMAGE",
        nombre_archivo: "escena_01.png",
        tipo_mime: "image/png",
      },
      {
        id: "2",
        tipo: "FINAL_VIDEOCLIP",
        nombre_archivo: "videoclip_final.mp4",
        tipo_mime: "video/mp4",
      },
      { id: "3", tipo: "VIDEO_CLIP", nombre_archivo: "clip_01.mp4", tipo_mime: "video/mp4" },
    ];
    const { principales, secundarios } = clasificarResultadosProceso("PRODUCE_VIDEOCLIP", items);
    expect(principales.map((x) => x.id)).toEqual(["2"]);
    expect(secundarios.map((x) => x.id)).toEqual(["1", "3"]);
  });
});
