import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { PaginaKaraoke } from "./PaginaKaraoke";

function mostrar() {
  const router = createMemoryRouter(
    [{ path: "/proyectos/:proyectoId/karaoke", element: <PaginaKaraoke /> }],
    { initialEntries: ["/proyectos/p1/karaoke"] },
  );
  render(
    <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("PaginaKaraoke", () => {
  it("muestra los módulos de separación, producción y grabación del estudio", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/proyectos/p1/procesos", () => HttpResponse.json([])),
      http.get("*/api/v1/proyectos/p1/activos", () =>
        HttpResponse.json([
          {
            id: "a1",
            proyecto_id: "p1",
            tipo: "ORIGINAL_AUDIO",
            origen: "UPLOADED",
            estado: "READY",
            nombre_archivo: "balada.wav",
            tipo_mime: "audio/wav",
            tamano_bytes: 512000,
            duracion_segundos: 180,
            metadatos: {},
            creado_en: "2026-12-21T08:00:00Z",
          },
        ]),
      ),
    );

    mostrar();

    expect(await screen.findByText("Estudio de karaoke")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Crear karaoke/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Separar pistas/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Cantar y mezclar/i })).toBeInTheDocument();
    expect(screen.getByText("Nueva producción karaoke")).toBeInTheDocument();
  });
});
