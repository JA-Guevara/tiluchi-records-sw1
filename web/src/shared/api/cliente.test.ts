import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";
import { servidorPruebas } from "@/test/servidor";
import { cliente, exigir } from "./cliente";
import { ErrorApi, mensajeParaUsuario } from "./errores";
import { sesion } from "./sesion";

describe("cliente de la API", () => {
  beforeEach(() => sesion.establecerToken("vencido"));

  it("ante un 401 renueva la sesión una sola vez y repite la petición", async () => {
    let renovaciones = 0;
    servidorPruebas.use(
      http.post("*/api/v1/auth/renovar", () => {
        renovaciones += 1;
        return HttpResponse.json({ access_token: "nuevo", token_type: "bearer" });
      }),
      http.get("*/api/v1/usuarios/me", ({ request }) =>
        request.headers.get("Authorization") === "Bearer nuevo"
          ? HttpResponse.json({
              id: "u1",
              correo: "artista@tiluchi.com",
              nombre: "Artista",
              rol: "USER",
            })
          : HttpResponse.json(
              { codigo: "AUTH_REQUIRED", mensaje: "Token vencido" },
              { status: 401 },
            ),
      ),
    );

    const usuario = await exigir(cliente.GET("/api/v1/usuarios/me"));

    expect(usuario.correo).toBe("artista@tiluchi.com");
    expect(renovaciones).toBe(1);
    expect(sesion.obtenerToken()).toBe("nuevo");
  });

  it("convierte {codigo, mensaje} del backend en ErrorApi con texto para el usuario", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/proyectos", () =>
        HttpResponse.json(
          { codigo: "ACCOUNT_BLOCKED", mensaje: "Cuenta bloqueada" },
          { status: 403 },
        ),
      ),
    );

    const error = await exigir(cliente.GET("/api/v1/proyectos")).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ErrorApi);
    expect(error).toMatchObject({ estado: 403, codigo: "ACCOUNT_BLOCKED" });
    expect(mensajeParaUsuario(error)).toContain("bloqueada");
  });
});
