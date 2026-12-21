import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { http, HttpResponse } from "msw";
import { ProveedorToast } from "@/shared/ui";
import { servidorPruebas } from "@/test/servidor";
import { BotonPushHeader } from "./BotonPushHeader";

const mockPush = vi.hoisted(() => ({
  estadoPushNavegador: vi.fn(async () => "inactivo" as "inactivo" | "activo" | "bloqueado"),
  activarPush: vi.fn(async () => undefined),
  desactivarPush: vi.fn(async () => undefined),
  sincronizarPush: vi.fn(async () => undefined),
}));

vi.mock("../api/push", () => mockPush);

describe("BotonPushHeader", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockPush.estadoPushNavegador.mockResolvedValue("inactivo");
  });

  it("activa el push y envía un aviso de prueba al hacer clic", async () => {
    let pruebasEnviadas = 0;
    let estadoActual: "inactivo" | "activo" = "inactivo";
    mockPush.estadoPushNavegador.mockImplementation(async () => estadoActual);
    mockPush.activarPush.mockImplementation(async () => {
      estadoActual = "activo";
    });
    mockPush.desactivarPush.mockImplementation(async () => {
      estadoActual = "inactivo";
    });

    servidorPruebas.use(
      http.post("*/api/v1/notificaciones/prueba", () => {
        pruebasEnviadas += 1;
        return HttpResponse.json({ enviados: 1, canal: "WEB_PUSH" });
      }),
    );

    const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={cliente}>
        <ProveedorToast>
          <BotonPushHeader />
        </ProveedorToast>
      </QueryClientProvider>,
    );

    const botonActivar = await screen.findByRole("button", {
      name: /Activar notificaciones push/i,
    });
    await userEvent.click(botonActivar);

    await waitFor(() => expect(mockPush.activarPush).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(pruebasEnviadas).toBe(1));
    expect(
      await screen.findByRole("button", { name: /Notificaciones push activas/i }),
    ).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /Notificaciones push activas/i }));
    await waitFor(() => expect(mockPush.desactivarPush).toHaveBeenCalledTimes(1));
  });
});
