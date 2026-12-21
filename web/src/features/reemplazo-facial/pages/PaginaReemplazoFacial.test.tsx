import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { PaginaReemplazoFacial } from "./PaginaReemplazoFacial";

function mostrar() {
  const router = createMemoryRouter(
    [{ path: "/proyectos/:proyectoId/reemplazo-facial", element: <PaginaReemplazoFacial /> }],
    { initialEntries: ["/proyectos/p1/reemplazo-facial"] },
  );
  render(
    <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("PaginaReemplazoFacial", () => {
  it("muestra el texto oficial de consentimiento obligatorio y botón de revocar si hay vigente", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/consentimientos/texto-oficial", () =>
        HttpResponse.json({
          texto_oficial: "Declaro contar con autorización expresa para el reemplazo facial.",
        }),
      ),
      http.get("*/api/v1/proyectos/p1/consentimientos", () =>
        HttpResponse.json([
          {
            id: "c1",
            proyecto_id: "p1",
            aceptado: true,
            vigente: true,
            texto_consentimiento: "Texto oficial",
            ip: "127.0.0.1",
            user_agent: "Vitest",
            activos_asociados: [],
            revocado_en: null,
            creado_en: "2026-12-21T08:00:00Z",
          },
        ]),
      ),
      http.get("*/api/v1/proyectos/p1/procesos", () => HttpResponse.json([])),
      http.get("*/api/v1/proyectos/p1/activos", () => HttpResponse.json([])),
    );

    mostrar();

    expect(await screen.findByText(/Declaro contar con autorización expresa/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Revocar" })).toBeInTheDocument();
  });
});
