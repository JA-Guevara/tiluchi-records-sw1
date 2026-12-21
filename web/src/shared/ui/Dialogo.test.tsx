import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Campo } from "./Formulario";
import { DialogoConfirmacion } from "./Dialogo";
import { ProveedorToast, useToast } from "./Toast";

function DisparadorToast() {
  const toast = useToast();
  return <button onClick={() => toast.exito("Guardado", "Cambios aplicados")}>Probar</button>;
}

describe("Sistema de diseño shared/ui", () => {
  it("DialogoConfirmacion exige palabraConfirmacion antes de habilitar confirmar (ACC-08)", async () => {
    const alConfirmar = vi.fn();
    render(
      <DialogoConfirmacion
        abierto
        titulo="Eliminar cuenta"
        mensaje="Se perderán tus datos."
        palabraConfirmacion="ELIMINAR"
        textoConfirmar="Sí, eliminar"
        alCancelar={() => undefined}
        alConfirmar={alConfirmar}
      />,
    );

    const boton = screen.getByRole("button", { name: "Sí, eliminar" });
    expect(boton).toBeDisabled();
    await userEvent.type(screen.getByPlaceholderText("ELIMINAR"), "ELIMINAR");
    expect(boton).toBeEnabled();
    await userEvent.click(boton);
    expect(alConfirmar).toHaveBeenCalledTimes(1);
  });

  it("ProveedorToast muestra avisos globales accesibles (UI-02)", async () => {
    render(
      <ProveedorToast>
        <DisparadorToast />
      </ProveedorToast>,
    );
    await userEvent.click(screen.getByRole("button", { name: "Probar" }));
    expect(screen.getByRole("status")).toHaveTextContent("Guardado");
  });

  it("Campo de contraseña permite alternar visibilidad (ACC-02)", async () => {
    render(<Campo etiqueta="Clave" type="password" defaultValue="secreta" />);
    const input = screen.getByLabelText("Clave") as HTMLInputElement;
    expect(input.type).toBe("password");
    await userEvent.click(screen.getByRole("button", { name: "Mostrar contraseña" }));
    expect(input.type).toBe("text");
  });
});
