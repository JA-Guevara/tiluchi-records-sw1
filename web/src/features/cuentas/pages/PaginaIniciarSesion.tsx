import { useActionState } from "react";
import { Link, useLocation, useNavigate } from "react-router";
import { mensajeParaUsuario } from "@/shared/api/errores";
import { Aviso, Boton, Panel } from "@/shared/ui";
import { useSesion } from "../components/ProveedorSesion";

const CAMPO =
  "mt-1 w-full rounded-md border border-zinc-300 bg-transparent px-3 py-2 text-sm dark:border-zinc-700";

export function PaginaIniciarSesion() {
  const { entrar } = useSesion();
  const navegar = useNavigate();
  const ubicacion = useLocation();
  const destino = (ubicacion.state as { desde?: string } | null)?.desde ?? "/panel";

  const [error, enviar, enviando] = useActionState(
    async (_anterior: string | null, datos: FormData) => {
      try {
        await entrar(String(datos.get("correo") ?? ""), String(datos.get("contrasena") ?? ""));
        navegar(destino, { replace: true });
        return null;
      } catch (fallo) {
        return mensajeParaUsuario(fallo);
      }
    },
    null,
  );

  return (
    <Panel>
      <h1 className="text-xl font-semibold">Iniciar sesión</h1>
      <form action={enviar} className="mt-4 space-y-4">
        <label className="block text-sm">
          Correo
          <input name="correo" type="email" required autoComplete="email" className={CAMPO} />
        </label>
        <label className="block text-sm">
          Contraseña
          <input
            name="contrasena"
            type="password"
            required
            autoComplete="current-password"
            className={CAMPO}
          />
        </label>
        {error && <Aviso tono="error">{error}</Aviso>}
        <Boton type="submit" disabled={enviando} className="w-full">
          {enviando ? "Entrando…" : "Entrar"}
        </Boton>
      </form>
      <div className="mt-4 flex justify-between text-sm">
        <Link to="/registro" className="text-brand-600 hover:underline">
          Crear cuenta
        </Link>
        <Link to="/recuperar" className="text-brand-600 hover:underline">
          Olvidé mi contraseña
        </Link>
      </div>
    </Panel>
  );
}
