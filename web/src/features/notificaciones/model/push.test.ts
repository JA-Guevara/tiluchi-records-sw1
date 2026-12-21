import { describe, expect, it } from "vitest";
import {
  calcularEstadoPush,
  claveAplicacion,
  entradaDesdeSuscripcion,
  mismaClave,
  nombreNavegador,
  textoEstadoPush,
  tonoDeAviso,
} from "./push";

const CHROME_WINDOWS =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36";

describe("notificaciones push (lógica pura)", () => {
  it("convierte la clave base64url a bytes y compara claves", () => {
    const bytes = claveAplicacion("AQID_-8");
    expect(Array.from(bytes)).toEqual([1, 2, 3, 255, 239]);
    expect(mismaClave(bytes.buffer, bytes)).toBe(true);
    expect(mismaClave(new Uint8Array([1, 2]).buffer, bytes)).toBe(false);
    expect(mismaClave(null, bytes)).toBe(false);
  });

  it("arma el registro del dispositivo con un nombre legible", () => {
    const entrada = entradaDesdeSuscripcion(
      { endpoint: "https://push.example/abc", keys: { p256dh: "k", auth: "a" } },
      CHROME_WINDOWS,
    );
    expect(entrada).toEqual({
      canal: "WEB_PUSH",
      destino: "https://push.example/abc",
      p256dh: "k",
      auth: "a",
      plataforma: "web",
      nombre: "Chrome en Windows",
    });
    expect(() => entradaDesdeSuscripcion({ endpoint: "https://x" }, CHROME_WINDOWS)).toThrow();
    expect(nombreNavegador("Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Firefox/140.0")).toBe(
      "Firefox en Linux",
    );
    expect(nombreNavegador(CHROME_WINDOWS.replace("Safari", "Edg/140 Safari"))).toBe(
      "Edge en Windows",
    );
  });

  it("decide el estado en el orden correcto", () => {
    const base = {
      soportado: true,
      servidorActivo: true,
      permiso: "granted" as const,
      suscrito: true,
    };
    expect(calcularEstadoPush(base)).toBe("activo");
    expect(calcularEstadoPush({ ...base, suscrito: false })).toBe("inactivo");
    expect(calcularEstadoPush({ ...base, permiso: "denied" })).toBe("bloqueado");
    expect(calcularEstadoPush({ ...base, servidorActivo: false })).toBe("sin-servidor");
    expect(calcularEstadoPush({ ...base, soportado: false })).toBe("no-soportado");
    expect(textoEstadoPush("bloqueado")).toMatch(/candado/);
  });

  it("asigna tonos de toast coherentes según el tipo de aviso", () => {
    expect(tonoDeAviso("PROCESO_COMPLETADO")).toBe("exito");
    expect(tonoDeAviso("PROCESO_FALLIDO")).toBe("error");
    expect(tonoDeAviso("CONSENTIMIENTO_REVOCADO")).toBe("error");
    expect(tonoDeAviso("REVISION_PENDIENTE")).toBe("info");
    expect(tonoDeAviso("PRUEBA")).toBe("info");
  });
});
