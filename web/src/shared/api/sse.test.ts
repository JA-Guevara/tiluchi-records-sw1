import { describe, expect, it } from "vitest";
import { analizarBloqueSse, leerEventos } from "./sse";

function flujo(trozos: string[]): ReadableStream<Uint8Array> {
  const codificador = new TextEncoder();
  return new ReadableStream({
    start(control) {
      trozos.forEach((trozo) => control.enqueue(codificador.encode(trozo)));
      control.close();
    },
  });
}

describe("avance en vivo (SSE)", () => {
  it("interpreta el formato del backend", () => {
    expect(analizarBloqueSse('event: progreso\ndata: {"progreso": 40}')).toEqual({
      evento: "progreso",
      datos: { progreso: 40 },
    });
    expect(analizarBloqueSse(": comentario")).toBeNull();
  });

  it("une eventos que llegan partidos en varios trozos", async () => {
    const eventos = [];
    for await (const evento of leerEventos(
      flujo([
        'event: progreso\ndata: {"progreso"',
        ': 10}\n\nevent: fin\ndata: {"progreso": 100}\n\n',
      ]),
    )) {
      eventos.push(evento);
    }
    expect(eventos.map((e) => e.evento)).toEqual(["progreso", "fin"]);
    expect(eventos[1]?.datos).toEqual({ progreso: 100 });
  });
});
