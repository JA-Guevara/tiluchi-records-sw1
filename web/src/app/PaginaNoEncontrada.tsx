import { Link } from "react-router";
import { Panel } from "@/shared/ui";

export function PaginaNoEncontrada() {
  return (
    <main className="mx-auto max-w-md p-8">
      <Panel>
        <h1 className="text-xl font-semibold">Página no encontrada</h1>
        <p className="mt-2 text-sm text-zinc-500">La dirección no existe.</p>
        <Link className="mt-4 inline-block text-brand-600 hover:underline" to="/">
          Volver al inicio
        </Link>
      </Panel>
    </main>
  );
}
