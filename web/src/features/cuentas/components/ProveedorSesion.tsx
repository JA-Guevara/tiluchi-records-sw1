import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  alCambiarToken,
  cerrarSesion,
  iniciarSesion,
  restaurarSesion,
  obtenerUsuarioActual,
} from "../api/sesion";
import { registrar } from "../api/cuentas";
import type { Dto } from "@/shared/api/tipos";
import type { UsuarioSesion } from "../api/tipos";
export type EstadoSesion =
  { fase: "cargando" } | { fase: "anonimo" } | { fase: "autenticado"; usuario: UsuarioSesion };
interface ValorSesion {
  estado: EstadoSesion;
  usuario: UsuarioSesion | null;
  entrar: (correo: string, contrasena: string) => Promise<void>;
  salir: (todos?: boolean) => Promise<void>;
  crearCuenta: (body: Dto<"RegistroEntrada">) => Promise<void>;
  refrescar: () => Promise<void>;
}
const ContextoSesion = createContext<ValorSesion | null>(null);
export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [estado, setEstado] = useState<EstadoSesion>({ fase: "cargando" });
  const cache = useQueryClient();
  useEffect(() => {
    let vigente = true;
    void restaurarSesion().then((usuario) => {
      if (vigente) setEstado(usuario ? { fase: "autenticado", usuario } : { fase: "anonimo" });
    });
    const quitar = alCambiarToken((token) => {
      if (!token) {
        cache.clear();
        setEstado((actual) => (actual.fase === "cargando" ? actual : { fase: "anonimo" }));
      }
    });
    return () => {
      vigente = false;
      quitar();
    };
  }, [cache]);
  const entrar = useCallback(
    async (correo: string, contrasena: string) => {
      const usuario = await iniciarSesion(correo, contrasena);
      cache.clear();
      setEstado({ fase: "autenticado", usuario });
    },
    [cache],
  );
  const crearCuenta = useCallback(
    async (body: Dto<"RegistroEntrada">) => {
      const usuario = await registrar(body);
      cache.clear();
      setEstado({ fase: "autenticado", usuario });
    },
    [cache],
  );
  const refrescar = useCallback(async () => {
    setEstado({ fase: "autenticado", usuario: await obtenerUsuarioActual() });
  }, []);
  const salir = useCallback(
    async (todos = false) => {
      try {
        await cerrarSesion(todos);
      } finally {
        cache.clear();
        setEstado({ fase: "anonimo" });
      }
    },
    [cache],
  );
  const valor = useMemo(
    () => ({
      estado,
      usuario: estado.fase === "autenticado" ? estado.usuario : null,
      entrar,
      salir,
      crearCuenta,
      refrescar,
    }),
    [estado, entrar, salir, crearCuenta, refrescar],
  );
  return <ContextoSesion.Provider value={valor}>{children}</ContextoSesion.Provider>;
}
export function useSesion() {
  const valor = useContext(ContextoSesion);
  if (!valor) throw new Error("Falta ProveedorSesion");
  return valor;
}
