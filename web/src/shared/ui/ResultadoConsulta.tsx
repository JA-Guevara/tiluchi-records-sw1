import type { ReactNode } from "react";
import { mensajeParaUsuario } from "@/shared/api/errores";
import { Aviso } from "./Aviso";
import { EsqueletoLista } from "./Esqueleto";

export function ResultadoConsulta({
  pendiente,
  error,
  children,
  filasEsqueleto = 2,
}: {
  pendiente: boolean;
  error: unknown;
  children: ReactNode;
  filasEsqueleto?: number;
}) {
  if (pendiente) return <EsqueletoLista filas={filasEsqueleto} />;
  if (error) return <Aviso tono="error">{mensajeParaUsuario(error)}</Aviso>;
  return <>{children}</>;
}
