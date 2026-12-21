import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { Check, Circle } from "lucide-react";
import { Campo, Formulario, Panel, valor } from "@/shared/ui";
import { useSesion } from "../components/ProveedorSesion";

export function PaginaRegistro() {
  const { crearCuenta } = useSesion();
  const navegar = useNavigate();
  const [pass, setPass] = useState("");

  const reglas = [
    { ok: pass.length >= 8, texto: "Al menos 8 caracteres" },
    { ok: /[a-zA-Z]/.test(pass), texto: "Incluye una letra" },
    { ok: /\d/.test(pass), texto: "Incluye un número" },
  ];
  const puntaje =
    reglas.filter((r) => r.ok).length + (pass.length >= 12 && /[^a-zA-Z0-9]/.test(pass) ? 1 : 0);
  const fuerza = !pass
    ? null
    : puntaje <= 1
      ? { texto: "Débil", color: "bg-red-500", ancho: "30%" }
      : puntaje === 2
        ? { texto: "Media", color: "bg-amber-500", ancho: "60%" }
        : { texto: "Fuerte", color: "bg-emerald-500", ancho: "100%" };

  return (
    <Panel>
      <div className="mb-5 space-y-1">
        <h1 className="text-2xl font-semibold">Crea tu cuenta</h1>
        <p className="text-sm text-zinc-500">
          Empieza a producir karaoke, videoclips y reemplazo facial en minutos.
        </p>
      </div>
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
        <Campo
          etiqueta="Nombre"
          name="nombre"
          placeholder="Tu nombre o nombre artístico"
          required
          autoComplete="name"
        />
        <Campo
          etiqueta="Correo"
          name="correo"
          type="email"
          placeholder="tu@correo.com"
          required
          autoComplete="email"
        />
        <div className="space-y-2">
          <Campo
            etiqueta="Contraseña"
            name="contrasena"
            type="password"
            value={pass}
            onChange={(e) => setPass(e.target.value)}
            required
            minLength={8}
            maxLength={72}
            autoComplete="new-password"
          />
          {fuerza && (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="text-zinc-500">Seguridad de la contraseña</span>
                <span className="font-medium">{fuerza.texto}</span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-zinc-200 dark:bg-zinc-800 overflow-hidden">
                <div
                  className={`h-full transition-all duration-200 ${fuerza.color}`}
                  style={{ width: fuerza.ancho }}
                />
              </div>
            </div>
          )}
          <ul className="grid sm:grid-cols-3 gap-1.5 pt-0.5 text-xs">
            {reglas.map((r) => (
              <li
                key={r.texto}
                className={
                  "flex items-center gap-1.5 " +
                  (r.ok ? "text-emerald-600 dark:text-emerald-400" : "text-zinc-500")
                }
              >
                {r.ok ? (
                  <Check size={13} aria-hidden="true" />
                ) : (
                  <Circle size={11} aria-hidden="true" />
                )}
                <span>{r.texto}</span>
              </li>
            ))}
          </ul>
        </div>
      </Formulario>
      <Link className="text-brand-600 text-sm block mt-4 hover:underline" to="/iniciar-sesion">
        Ya tengo cuenta · Iniciar sesión
      </Link>
    </Panel>
  );
}
