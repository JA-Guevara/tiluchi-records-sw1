import { describe, expect, it } from "vitest";
import {
  chipsPorPantalla,
  etiquetaProveedor,
  resolverContextoDesdeRuta,
  sugerenciaProactivaDesdeAviso,
} from "./contexto";

describe("contexto del asistente flotante Tiluchi", () => {
  it("deduce pantalla, proyecto_id y proceso_id desde la URL", () => {
    expect(resolverContextoDesdeRuta("/proyectos/p1/karaoke", "")).toEqual({
      pantalla: "karaoke",
      etiqueta: "Estudio de karaoke",
      proyecto_id: "p1",
      proceso_id: null,
    });
    expect(resolverContextoDesdeRuta("/proyectos/p9/procesos", "?proceso=j4")).toEqual({
      pantalla: "procesos",
      etiqueta: "Procesos y cola",
      proyecto_id: "p9",
      proceso_id: "j4",
    });
    expect(resolverContextoDesdeRuta("/panel", "").pantalla).toBe("panel");
  });

  it("entrega chips específicos por pantalla y distingue el respaldo local", () => {
    expect(chipsPorPantalla("karaoke").length).toBeGreaterThanOrEqual(2);
    expect(etiquetaProveedor("respaldo_local").esRespaldo).toBe(true);
    expect(etiquetaProveedor("gemini").esRespaldo).toBe(false);
  });

  it("convierte avisos fallidos o de revisión en sugerencias proactivas (IA-07)", () => {
    expect(
      sugerenciaProactivaDesdeAviso({
        id: "a1",
        tipo: "PROCESO_FALLIDO",
        titulo: "Falló: Karaoke",
        enlace: "/proyectos/p1/procesos?proceso=j1",
      })?.pregunta,
    ).toContain("falló");
    expect(
      sugerenciaProactivaDesdeAviso({
        id: "a2",
        tipo: "PROCESO_COMPLETADO",
        titulo: "Terminó: Karaoke",
      }),
    ).toBeNull();
  });
});
