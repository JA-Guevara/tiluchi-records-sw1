import { useState } from "react";
import { Link } from "react-router";
import { Campo, Formulario, Panel, Aviso, valor } from "@/shared/ui";
import { recuperar } from "../api/cuentas";
export function PaginaRecuperar() {
  const [mensaje, setMensaje] = useState("");
  return (
    <Panel>
      <h1 className="text-2xl font-semibold mb-5">Recuperar contraseña</h1>
      <Formulario
        texto="Enviar enlace"
        enviar={async (d) => {
          setMensaje((await recuperar(valor(d, "correo"))).mensaje);
        }}
      >
        <Campo etiqueta="Correo" name="correo" type="email" required />
      </Formulario>
      {mensaje && <Aviso>{mensaje}</Aviso>}
      <Link className="text-brand-600 text-sm block mt-4" to="/iniciar-sesion">
        Volver al inicio de sesión
      </Link>
    </Panel>
  );
}
