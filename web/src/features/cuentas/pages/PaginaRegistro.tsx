import { Link, useNavigate } from "react-router";
import { Campo, Formulario, Panel, valor } from "@/shared/ui";
import { useSesion } from "../components/ProveedorSesion";
export function PaginaRegistro() {
  const { crearCuenta } = useSesion();
  const navegar = useNavigate();
  return (
    <Panel>
      <h1 className="text-2xl font-semibold mb-5">Crea tu cuenta</h1>
      <Formulario
        texto="Registrarme"
        enviar={async (d) => {
          await crearCuenta({
            nombre: valor(d, "nombre"),
            correo: valor(d, "correo"),
            contrasena: valor(d, "contrasena"),
          });
          navegar("/panel", { replace: true });
        }}
      >
        <Campo etiqueta="Nombre" name="nombre" required autoComplete="name" />
        <Campo etiqueta="Correo" name="correo" type="email" required autoComplete="email" />
        <Campo
          etiqueta="Contraseña"
          name="contrasena"
          type="password"
          required
          minLength={8}
          maxLength={72}
          autoComplete="new-password"
        />
      </Formulario>
      <Link className="text-brand-600 text-sm block mt-4" to="/iniciar-sesion">
        Ya tengo cuenta
      </Link>
    </Panel>
  );
}
