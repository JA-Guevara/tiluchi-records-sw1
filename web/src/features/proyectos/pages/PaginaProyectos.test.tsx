import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { PaginaProyectos } from "./PaginaProyectos";

function mostrar() {
  const router = createMemoryRouter([{ path: "/proyectos", element: <PaginaProyectos /> }], {
    initialEntries: ["/proyectos"],
  });
  render(
    <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("PaginaProyectos", () => {
  it("muestra los proyectos que devuelve el backend", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/proyectos", () =>
        HttpResponse.json({
          items: [
            {
              id: "p1",
              usuario_id: "u1",
              titulo: "Mi primer tema",
              descripcion: null,
              portada_activo_id: null,
              creado_en: "2026-12-20T12:00:00Z",
              actualizado_en: "2026-12-20T12:00:00Z",
            },
          ],
          total: 1,
          pagina: 1,
          tamano: 20,
        }),
      ),
    );

    mostrar();

    expect(await screen.findByText("Mi primer tema")).toBeInTheDocument();
  });

  it("explica el error con el texto del código del backend", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/proyectos", () =>
        HttpResponse.json({ codigo: "ACCOUNT_BLOCKED", mensaje: "Bloqueada" }, { status: 403 }),
      ),
    );

    mostrar();

    expect(await screen.findByRole("alert")).toHaveTextContent("bloqueada");
  });
});
