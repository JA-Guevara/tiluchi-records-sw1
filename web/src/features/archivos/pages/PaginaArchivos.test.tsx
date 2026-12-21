import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { PaginaArchivos } from "./PaginaArchivos";

function mostrar() {
  const router = createMemoryRouter(
    [{ path: "/proyectos/:proyectoId/archivos", element: <PaginaArchivos /> }],
    { initialEntries: ["/proyectos/p1/archivos"] },
  );
  render(
    <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("PaginaArchivos", () => {
  it("lista los archivos del proyecto con su tipo y duración", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/proyectos/p1/activos", () =>
        HttpResponse.json([
          {
            id: "a1",
            proyecto_id: "p1",
            tipo: "ORIGINAL_AUDIO",
            origen: "UPLOADED",
            estado: "READY",
            nombre_archivo: "cumbia_master.wav",
            tipo_mime: "audio/wav",
            tamano_bytes: 204800,
            duracion_segundos: 120.5,
            metadatos: {},
            creado_en: "2026-12-21T08:00:00Z",
          },
        ]),
      ),
    );

    mostrar();

    expect(await screen.findByText("cumbia_master.wav")).toBeInTheDocument();
    expect(screen.getByText("Canción / Audio")).toBeInTheDocument();
    expect(screen.getByText("Listo")).toBeInTheDocument();
  });
});
