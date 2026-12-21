/**
 * Guarda automática de arquitectura de la web (equivale a tests/test_architecture.py del backend).
 */
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, posix, relative, sep } from "node:path";
import { describe, expect, it } from "vitest";

// Vitest corre desde la raíz de web/ (en jsdom, import.meta.url no es una ruta de archivo).
const SRC = join(process.cwd(), "src");

function listar(carpeta: string): string[] {
  return readdirSync(carpeta).flatMap((nombre) => {
    const ruta = join(carpeta, nombre);
    if (statSync(ruta).isDirectory()) return listar(ruta);
    return /\.(ts|tsx)$/.test(nombre) ? [ruta] : [];
  });
}

const ARCHIVOS = listar(SRC)
  .map((ruta) => ({
    ruta: relative(SRC, ruta).split(sep).join("/"),
    texto: readFileSync(ruta, "utf8"),
  }))
  .filter((a) => !a.ruta.endsWith("esquema.d.ts"));
const CODIGO = ARCHIVOS.filter((a) => !/\.test\.tsx?$/.test(a.ruta));
const FEATURES = readdirSync(join(SRC, "features")).filter((n) =>
  statSync(join(SRC, "features", n)).isDirectory(),
);

function importaciones(texto: string): string[] {
  const patron =
    /(?:import|export)\s[^'"]*?from\s+["']([^"']+)["']|import\(\s*["']([^"']+)["']\s*\)/g;
  return [...texto.matchAll(patron)].map((m) => m[1] ?? m[2] ?? "");
}

/** Devuelve la ruta destino dentro de src/ ("features/x/...") de un import "@/..." o relativo. */
function destino(origen: string, especificador: string): string | null {
  if (especificador.startsWith("@/")) return especificador.slice(2);
  if (especificador.startsWith("."))
    return posix.normalize(posix.join(dirname(origen), especificador));
  return null;
}

function violaciones(
  filtro: (ruta: string) => boolean,
  prohibido: (ruta: string, imp: string) => boolean,
): string[] {
  return CODIGO.filter((a) => filtro(a.ruta)).flatMap((a) =>
    importaciones(a.texto)
      .filter((imp) => prohibido(a.ruta, imp))
      .map((imp) => `${a.ruta} → ${imp}`),
  );
}

describe("arquitectura de la web", () => {
  it("cada feature tiene su index.ts como única puerta", () => {
    expect(FEATURES.filter((f) => !existsSync(join(SRC, "features", f, "index.ts")))).toEqual([]);
  });

  it("shared/ es técnico: no importa features ni app", () => {
    expect(
      violaciones(
        (r) => r.startsWith("shared/"),
        (r, imp) => /^(features|app)(\/|$)/.test(destino(r, imp) ?? ""),
      ),
    ).toEqual([]);
  });

  it("una feature solo importa el index.ts de otra feature", () => {
    expect(
      violaciones(
        (r) => r.startsWith("features/"),
        (r, imp) => {
          const propia = r.split("/")[1];
          const partes = (destino(r, imp) ?? "").split("/");
          return partes[0] === "features" && partes[1] !== propia && partes.length > 2;
        },
      ),
    ).toEqual([]);
  });

  it("no existen dependencias circulares entre features", () => {
    const grafo = new Map<string, Set<string>>();
    for (const f of FEATURES) grafo.set(f, new Set());
    for (const a of CODIGO.filter((x) => x.ruta.startsWith("features/"))) {
      const origen = a.ruta.split("/")[1];
      for (const imp of importaciones(a.texto)) {
        const partes = (destino(a.ruta, imp) ?? "").split("/");
        if (partes[0] === "features" && partes[1] && partes[1] !== origen) {
          grafo.get(origen)?.add(partes[1]);
        }
      }
    }
    const ciclos: string[] = [];
    const visitado = new Set<string>();
    const enPila = new Set<string>();
    function dfs(nodo: string, camino: string[]) {
      visitado.add(nodo);
      enPila.add(nodo);
      for (const vecino of grafo.get(nodo) ?? []) {
        if (enPila.has(vecino)) {
          ciclos.push([...camino, vecino].join(" → "));
        } else if (!visitado.has(vecino)) {
          dfs(vecino, [...camino, vecino]);
        }
      }
      enPila.delete(nodo);
    }
    for (const f of FEATURES) {
      if (!visitado.has(f)) dfs(f, [f]);
    }
    expect(ciclos).toEqual([]);
  });

  it("model/ es TypeScript puro: sin React ni API", () => {
    expect(
      violaciones(
        (r) => /^features\/[^/]+\/model\//.test(r),
        (r, imp) =>
          /^(react|react-dom|react-router|openapi-fetch|@tanstack\/)/.test(imp) ||
          /^shared\/api(\/|$)|^features\/[^/]+\/api(\/|$)/.test(destino(r, imp) ?? ""),
      ),
    ).toEqual([]);
  });

  it("las pantallas y componentes no usan el cliente directo: pasan por ../api/", () => {
    expect(
      violaciones(
        (r) => /^features\/[^/]+\/(pages|components)\//.test(r),
        (r, imp) =>
          imp === "openapi-fetch" || /^shared\/api\/(cliente|sse)$/.test(destino(r, imp) ?? ""),
      ),
    ).toEqual([]);
  });

  it("solo shared/api llama a fetch", () => {
    expect(
      CODIGO.filter((a) => !a.ruta.startsWith("shared/api/") && /\bfetch\(/.test(a.texto)).map(
        (a) => a.ruta,
      ),
    ).toEqual([]);
  });

  it("nunca guarda tokens de sesión en localStorage ni sessionStorage", () => {
    const patron = /(?:localStorage|sessionStorage)\.setItem\([^)]*(?:token|jwt|auth|bearer)/i;
    expect(CODIGO.filter((a) => patron.test(a.texto)).map((a) => a.ruta)).toEqual([]);
  });

  it("no usa confirm() ni window.confirm(): toda confirmación usa DialogoConfirmacion (UI-01)", () => {
    expect(CODIGO.filter((a) => /\bconfirm\s*\(/.test(a.texto)).map((a) => a.ruta)).toEqual([]);
  });
});
