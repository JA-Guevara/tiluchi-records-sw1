import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { http, HttpResponse } from "msw";
import { servidorPruebas } from "@/test/servidor";
import { ProveedorToast } from "@/shared/ui";
import { BurbujaAsistente } from "./BurbujaAsistente";

describe("BurbujaAsistente", () => {
  it("detecta la pantalla actual, muestra chips y permite abrir el chat flotante", async () => {
    servidorPruebas.use(http.get("*/api/v1/notificaciones", () => HttpResponse.json([])));
    const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={cliente}>
        <ProveedorToast>
          <MemoryRouter initialEntries={["/proyectos/p1/karaoke"]}>
            <BurbujaAsistente />
          </MemoryRouter>
        </ProveedorToast>
      </QueryClientProvider>,
    );

    const boton = screen.getByRole("button", { name: /Abrir asistente Tiluchi/i });
    await userEvent.click(boton);
    expect(screen.getByRole("dialog", { name: "Asistente creativo Tiluchi" })).toBeInTheDocument();
    expect(screen.getByText(/Viendo: Estudio de karaoke/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "¿Qué calidad me conviene?" })).toBeInTheDocument();
  });
});
