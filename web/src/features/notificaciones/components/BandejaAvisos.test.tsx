import { describe, expect, it } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router";
import { http, HttpResponse } from "msw";
import { ProveedorToast } from "@/shared/ui";
import { servidorPruebas } from "@/test/servidor";
import { BandejaAvisos } from "./BandejaAvisos";

describe("BandejaAvisos", () => {
  it("muestra avisos, enlace a preferencias y lanza toast en vivo al llegar un aviso nuevo", async () => {
    let avisosActuales = [
      {
        id: "aviso-1",
        tipo: "REVISION_PENDIENTE",
        titulo: "Para revisar: Karaoke",
        cuerpo: "La letra está lista.",
        enlace: "/proyectos/p1/procesos",
        proceso_id: "proc-1",
        proyecto_id: "p1",
        estado: "PENDIENTE",
        leida_en: null,
        creada_en: "2026-12-21T10:00:00Z",
      },
    ];

    servidorPruebas.use(
      http.get("*/api/v1/notificaciones", () => HttpResponse.json(avisosActuales)),
      http.get("*/api/v1/notificaciones/no-leidas/cantidad", () =>
        HttpResponse.json({ cantidad: avisosActuales.length }),
      ),
      http.post("*/api/v1/notificaciones/leer-todas", () => {
        avisosActuales = [];
        return HttpResponse.json({ ok: true });
      }),
    );

    const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter>
        <QueryClientProvider client={cliente}>
          <ProveedorToast>
            <BandejaAvisos />
          </ProveedorToast>
        </QueryClientProvider>
      </MemoryRouter>,
    );

    const botonCampana = await screen.findByRole("button", { name: /Avisos: 1 sin leer/ });
    await userEvent.click(botonCampana);

    expect(await screen.findByText("Para revisar: Karaoke")).toBeInTheDocument();
    const enlacePrefs = screen.getByRole("link", { name: /Preferencias y dispositivos/ });
    expect(enlacePrefs).toHaveAttribute("href", "/perfil?tab=notificaciones");

    avisosActuales = [
      {
        id: "aviso-2",
        tipo: "PROCESO_COMPLETADO",
        titulo: "Terminó: Videoclip",
        cuerpo: "Tu video final está listo.",
        enlace: "/proyectos/p1/archivos",
        proceso_id: "proc-2",
        proyecto_id: "p1",
        estado: "PENDIENTE",
        leida_en: null,
        creada_en: "2026-12-21T10:01:00Z",
      },
      ...avisosActuales,
    ];
    await cliente.invalidateQueries({ queryKey: ["notificaciones"] });

    await waitFor(() => {
      expect(screen.getAllByText("Terminó: Videoclip").length).toBeGreaterThanOrEqual(2);
    });
  });
});
