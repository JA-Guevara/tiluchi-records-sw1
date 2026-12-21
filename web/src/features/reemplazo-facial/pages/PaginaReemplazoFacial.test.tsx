import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { ProveedorToast } from "@/shared/ui";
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
      <ProveedorToast>
        <RouterProvider router={router} />
      </ProveedorToast>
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
      http.get("*/api/v1/cola/estado", () =>
        HttpResponse.json({ pendientes: 0, gpu_ocupada: false, ia_conectada: true }),
      ),
      http.get("*/api/v1/proyectos/p1/procesos", () => HttpResponse.json([])),
      http.get("*/api/v1/proyectos/p1/activos", () => HttpResponse.json([])),
    );

    mostrar();

    expect(await screen.findByText(/Declaro contar con autorización expresa/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Revocar" })).toBeInTheDocument();
  });

  it("muestra rostros detectados en el Paso 3, compara contra fotograma_original_activo_id y permite aplicar al vídeo", async () => {
    const vistasConsultadas: string[] = [];
    let bodyReemplazoFinal: Record<string, unknown> | null = null;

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
      http.get("*/api/v1/proyectos/p1/activos", () => HttpResponse.json([])),
      http.get("*/api/v1/cola/estado", () =>
        HttpResponse.json({ pendientes: 0, gpu_ocupada: false, ia_conectada: true }),
      ),
      http.get("*/api/v1/proyectos/p1/procesos", () =>
        HttpResponse.json([
          {
            id: "proc-preview",
            proyecto_id: "p1",
            tipo: "FACE_SWAP_PREVIEW",
            estado: "COMPLETED",
            progreso_porcentaje: 100,
            etapa_actual: "vista_previa",
            mensaje_error: null,
            creado_en: "2026-12-21T10:00:00Z",
            actualizado_en: "2026-12-21T10:00:10Z",
          },
          {
            id: "proc-analisis",
            proyecto_id: "p1",
            tipo: "ANALYZE_VIDEO_FACES",
            estado: "COMPLETED",
            progreso_porcentaje: 100,
            etapa_actual: "analizar_rostros",
            mensaje_error: null,
            creado_en: "2026-12-21T09:50:00Z",
            actualizado_en: "2026-12-21T09:51:00Z",
          },
        ]),
      ),
      http.get("*/api/v1/procesos/proc-analisis", () =>
        HttpResponse.json({
          id: "proc-analisis",
          proyecto_id: "p1",
          tipo: "ANALYZE_VIDEO_FACES",
          estado: "COMPLETED",
          progreso_porcentaje: 100,
          etapa_actual: "analizar_rostros",
          mensaje_error: null,
          entrada: { video_activo_id: "vid-1" },
          resultado: {
            video_activo_id: "vid-1",
            cantidad: 1,
            rostros: [
              {
                segundo: 2,
                frame_referencia: 48,
                posicion_rostro: 0,
                miniatura_activo_id: "mini-1",
              },
            ],
          },
          etapas: [],
          creado_en: "2026-12-21T09:50:00Z",
          actualizado_en: "2026-12-21T09:51:00Z",
        }),
      ),
      http.get("*/api/v1/procesos/proc-preview", () =>
        HttpResponse.json({
          id: "proc-preview",
          proyecto_id: "p1",
          tipo: "FACE_SWAP_PREVIEW",
          estado: "COMPLETED",
          progreso_porcentaje: 100,
          etapa_actual: "vista_previa",
          mensaje_error: null,
          entrada: {
            video_activo_id: "vid-1",
            foto_activo_id: "selfie-1",
            frame_referencia: 48,
            posicion_rostro: 0,
            calidad: "rapida",
            modo_selector: "reference",
            distancia_rostro: 0.65,
          },
          resultado: {
            fotograma_original_activo_id: "orig-frame-1",
            vista_previa_activo_id: "prev-frame-1",
          },
          etapas: [],
          creado_en: "2026-12-21T10:00:00Z",
          actualizado_en: "2026-12-21T10:00:10Z",
        }),
      ),
      http.get("*/api/v1/activos/:id/vista", ({ params }) => {
        vistasConsultadas.push(String(params.id));
        return HttpResponse.json({
          url: "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
          nombre_archivo: `${params.id}.jpg`,
        });
      }),
      http.post("*/api/v1/proyectos/p1/reemplazo-facial", async ({ request }) => {
        bodyReemplazoFinal = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({
          proceso_id: "proc-final",
          proyecto_id: "p1",
          tipo: "FACE_SWAP",
          estado: "PENDING",
          posicion_cola: 1,
          creado_en: "2026-12-21T10:05:00Z",
        });
      }),
    );

    mostrar();

    expect(await screen.findByText(/Rostros detectados en el vídeo \(1\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Rostro 1 activo \(frame 48\)/i)).toBeInTheDocument();

    const btnAplicar = await screen.findByRole("button", {
      name: /Aplicar este rostro al vídeo completo/i,
    });
    expect(vistasConsultadas).toContain("orig-frame-1");
    expect(vistasConsultadas).toContain("prev-frame-1");
    expect(vistasConsultadas).not.toContain("selfie-1");

    await userEvent.click(btnAplicar);
    await waitFor(() => expect(bodyReemplazoFinal).not.toBeNull());
    expect(bodyReemplazoFinal).toMatchObject({
      video_activo_id: "vid-1",
      foto_activo_id: "selfie-1",
      frame_referencia: 48,
      calidad: "rapida",
      modo_selector: "reference",
      distancia_rostro: 0.65,
    });
  });
});
