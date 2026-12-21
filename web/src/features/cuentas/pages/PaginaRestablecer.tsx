import { Link, useSearchParams, useNavigate } from "react-router";
import { Campo, Formulario, Panel, valor } from "@/shared/ui";
import { restablecer } from "../api/cuentas";
export function PaginaRestablecer() {
  const [params] = useSearchParams();
  const navegar = useNavigate();
  return (
    <Panel>
      <h1 className="mb-5 text-2xl font-semibold">Nueva contraseña</h1>
      <Formulario
        texto="Restablecer"
        enviar={async (d) => {
          await restablecer(valor(d, "token"), valor(d, "password"));
          navegar("/iniciar-sesion");
        }}
      >
        <Campo
          etiqueta="Código de recuperación"
          name="token"
          defaultValue={params.get("token") ?? ""}
          required
        />
        <Campo
          etiqueta="Nueva contraseña"
          name="password"
          type="password"
          required
          minLength={8}
          maxLength={72}
        />
      </Formulario>
      <Link to="/iniciar-sesion" className="block mt-4 text-brand-600 text-sm">
        Volver
      </Link>
    </Panel>
  );
}
