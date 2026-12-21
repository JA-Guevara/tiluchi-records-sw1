import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { servidorPruebas } from "@/test/servidor";
import { ProveedorSesion } from "../components/ProveedorSesion";
import { PaginaIniciarSesion } from "./PaginaIniciarSesion";

function mostrar() {
  const router = createMemoryRouter(
    [
      { path: "/iniciar-sesion", element: <PaginaIniciarSesion /> },
      { path: "/panel", element: <div>Panel principal</div> },
    ],
    { initialEntries: ["/iniciar-sesion"] },
  );
  render(
    <QueryClientProvider client={crearClienteConsultas({ reintentos: false })}>
      <ProveedorSesion>
        <RouterProvider router={router} />
      </ProveedorSesion>
    </QueryClientProvider>,
  );
}

describe("PaginaIniciarSesion", () => {
  it("muestra error traducido si las credenciales fallan", async () => {
    servidorPruebas.use(
      http.post("*/api/v1/auth/renovar", () => HttpResponse.json({}, { status: 401 })),
      http.post("*/api/v1/auth/sesion", () =>
        HttpResponse.json(
          { codigo: "INVALID_CREDENTIALS", mensaje: "Credenciales inválidas" },
          { status: 401 },
        ),
      ),
    );

    const usuario = userEvent.setup();
    mostrar();

    await usuario.type(screen.getByLabelText(/Correo/i), "artista@tiluchi.com");
    await usuario.type(screen.getByLabelText(/Contraseña/i), "Incorrecta1");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/credenciales|correo|contraseña/i);
  });
});
