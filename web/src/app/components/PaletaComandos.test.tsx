import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { PaletaComandos } from "./PaletaComandos";

describe("PaletaComandos (PAN-03)", () => {
  it("abre con botón o Ctrl+K, filtra proyectos y navega al elegir", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/proyectos", () =>
        HttpResponse.json({
          items: [
            {
              id: "p9",
              usuario_id: "u1",
              titulo: "Cumbia Estelar",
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
    const router = createMemoryRouter(
      [
        { path: "/", element: <PaletaComandos /> },
        { path: "/proyectos/:id/karaoke", element: <h1>Destino Karaoke</h1> },
      ],
      { initialEntries: ["/"] },
    );
    render(
      <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    );

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: /Búsqueda rápida/i }));
    const input = await screen.findByLabelText("Filtrar comandos y proyectos");
    await user.type(input, "Karaoke");
    const opcion = await screen.findByText("Karaoke · Cumbia Estelar");
    await user.click(opcion);
    expect(await screen.findByText("Destino Karaoke")).toBeInTheDocument();
  });
});
