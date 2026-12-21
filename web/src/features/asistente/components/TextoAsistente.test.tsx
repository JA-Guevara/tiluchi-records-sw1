import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { limpiarTextoAsistente, TextoAsistente } from "./TextoAsistente";

describe("TextoAsistente", () => {
  it("elimina bloques técnicos ```acciones y renderiza negritas y listas limpias", () => {
    const bruto =
      '¡Hola! Bienvenido a **TiluchiRecords**.\n\n- Sube tu canción\n- Elige un estilo\n\n```acciones\n[{"tipo":"crear_proyecto"}]\n```';
    expect(limpiarTextoAsistente(bruto)).not.toContain("acciones");

    render(<TextoAsistente texto={bruto} />);
    expect(screen.getByText("TiluchiRecords").tagName).toBe("STRONG");
    expect(screen.getByText("Sube tu canción")).toBeInTheDocument();
    expect(screen.queryByText(/crear_proyecto/)).not.toBeInTheDocument();
  });
});
