import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { ProveedorSesion } from "@/features/cuentas";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { PaginaAdministracion } from "./PaginaAdministracion";

function mostrar() {
  const router = createMemoryRouter(
    [{ path: "/administracion", element: <PaginaAdministracion /> }],
    { initialEntries: ["/administracion"] },
  );
  render(
    <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
      <ProveedorSesion>
        <RouterProvider router={router} />
      </ProveedorSesion>
    </QueryClientProvider>,
  );
}

describe("PaginaAdministracion", () => {
  it("muestra usuarios y estado del sistema cuando el usuario es ADMIN", async () => {
    servidorPruebas.use(
      http.post("*/api/v1/auth/renovar", () => HttpResponse.json({ access_token: "tok-admin" })),
      http.get("*/api/v1/usuarios/me", () =>
        HttpResponse.json({
          id: "u-admin",
          correo: "admin@tiluchi.com",
          nombre: "Admin",
          telefono: null,
          rol: "ADMIN",
          activo: true,
          creado_en: "2026-12-21T08:00:00Z",
        }),
      ),
      http.get("*/api/v1/admin/usuarios", () =>
        HttpResponse.json({
          items: [
            {
              id: "u1",
              correo: "artista@tiluchi.com",
              nombre: "Artista Uno",
              rol: "USER",
              activo: true,
              creado_en: "2026-12-21T08:00:00Z",
            },
          ],
          total: 1,
          pagina: 1,
          tamano: 20,
        }),
      ),
      http.get("*/api/v1/admin/sistema/estado", () =>
        HttpResponse.json({
          servidor_modelos: { disponible: true },
          modelos: [],
          ollama: { disponible: true, modelos: ["qwen3:4b"] },
          cola: { pendientes: 0, gpu_ocupada: false, tipos_registrados: [] },
        }),
      ),
      http.get("*/api/v1/admin/procesos", () =>
        HttpResponse.json({ items: [], total: 0, pagina: 1, tamano: 20 }),
      ),
      http.get("*/api/v1/admin/auditoria", () =>
        HttpResponse.json({ items: [], total: 0, pagina: 1, tamano: 50 }),
      ),
    );

    mostrar();

    expect(await screen.findByText("artista@tiluchi.com")).toBeInTheDocument();
  });
});
