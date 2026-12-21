import { describe, expect, it } from "vitest";
import { formatearBytes, formatearDuracion } from "./formato";

describe("formatearDuracion (reciclada de la web anterior)", () => {
  it("formatea segundos como m:ss", () => {
    expect(formatearDuracion(0)).toBe("0:00");
    expect(formatearDuracion(5)).toBe("0:05");
    expect(formatearDuracion(65)).toBe("1:05");
  });
  it("redondea y no baja de cero", () => {
    expect(formatearDuracion(59.6)).toBe("1:00");
    expect(formatearDuracion(-10)).toBe("0:00");
  });
  it("sigue contando minutos pasada la hora", () => {
    expect(formatearDuracion(3661)).toBe("61:01");
  });
});

describe("formatearBytes", () => {
  it("usa la unidad adecuada", () => {
    expect(formatearBytes(0)).toBe("0 B");
    expect(formatearBytes(1536)).toBe("1.5 KB");
    expect(formatearBytes(5 * 1024 ** 2)).toBe("5.0 MB");
  });
});
