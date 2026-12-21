import { QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { ProveedorSesion } from "@/features/cuentas";
import { crearClienteConsultas } from "@/shared/api/consultas";
import { ProveedorToast } from "@/shared/ui";

export function Proveedores({ children }: { children: ReactNode }) {
  const [consultas] = useState(() => crearClienteConsultas());
  return (
    <QueryClientProvider client={consultas}>
      <ProveedorToast>
        <ProveedorSesion>{children}</ProveedorSesion>
      </ProveedorToast>
    </QueryClientProvider>
  );
}
