import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { http, HttpResponse } from "msw";
import { servidorPruebas } from "@/test/servidor";
import { PanelNotificaciones } from "./PanelNotificaciones";

describe("PanelNotificaciones", () => {
  it("muestra dispositivos Android registrados y envía aviso de prueba con conteo", async () => {
    servidorPruebas.use(
      http.get("*/api/v1/notificaciones/push/configuracion", () =>
        HttpResponse.json({
          canales_activos: ["FCM", "WEB_PUSH"],
          clave_publica_web_push:
            "BEl62iUYgUivxIkv69yViEuiBIa-Ib9-SkvMeAtA3LFgDzkrxZJjSgSnfckjBJuBkr3qBUYIHBQFLXYp5Nksh8U",
        }),
      ),
      http.get("*/api/v1/notificaciones/preferencias", () =>
        HttpResponse.json({
          push_habilitado: true,
          tipos_silenciados: [],
          tipos_disponibles: [
            { tipo: "PROCESO_COMPLETADO", nombre: "Cuando un proceso termina" },
            { tipo: "PROCESO_FALLIDO", nombre: "Cuando un proceso falla" },
          ],
        }),
      ),
      http.get("*/api/v1/notificaciones/dispositivos", () =>
        HttpResponse.json([
          {
            id: "disp-android-1",
            canal: "FCM",
            plataforma: "android",
            nombre: "Celular Android",
            creado_en: "2026-12-21T08:00:00Z",
            ultimo_uso_en: null,
          },
        ]),
      ),
      http.post("*/api/v1/notificaciones/prueba", () => HttpResponse.json({ dispositivos: 1 })),
    );

    const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={cliente}>
        <PanelNotificaciones />
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/Celular Android/)).toBeInTheDocument();
    const boton = await screen.findByRole("button", { name: "Enviar aviso de prueba" });
    await userEvent.click(boton);
    expect(
      await screen.findByText("Aviso de prueba enviado a 1 dispositivo(s)."),
    ).toBeInTheDocument();
  });
});
