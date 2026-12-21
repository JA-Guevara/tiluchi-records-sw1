import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { PaginaAsistente } from "./PaginaAsistente";

function mostrar() {
  const router = createMemoryRouter([{ path: "/asistente", element: <PaginaAsistente /> }], {
    initialEntries: ["/asistente"],
  });
  render(
    <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("PaginaAsistente", () => {
  it("carga proyectos de contexto disponibles para el asistente creativo", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/proyectos", () =>
        HttpResponse.json({
          items: [
            {
              id: "p1",
              usuario_id: "u1",
              titulo: "Proyecto Sinfónico",
              descripcion: null,
              portada_activo_id: null,
              creado_en: "2026-12-21T08:00:00Z",
              actualizado_en: "2026-12-21T08:00:00Z",
            },
          ],
          total: 1,
          pagina: 1,
          tamano: 20,
        }),
      ),
    );

    mostrar();

    expect(await screen.findByText("Asistente creativo")).toBeInTheDocument();
    expect(await screen.findByRole("option", { name: "Proyecto Sinfónico" })).toBeInTheDocument();
  });
});
