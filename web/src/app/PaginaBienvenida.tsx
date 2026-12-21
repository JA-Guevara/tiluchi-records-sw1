import { Link, Navigate } from "react-router";
import { useSesion } from "@/features/cuentas";
import { Music, Video, Mic, Users } from "lucide-react";
export function PaginaBienvenida() {
  const { usuario } = useSesion();
  if (usuario) return <Navigate to="/panel" replace />;
  return (
    <main className="min-h-screen bg-zinc-950 text-white">
      <header className="flex justify-between items-center max-w-6xl mx-auto p-5">
        <span className="text-xl font-bold">
          Tiluchi<span className="text-brand-400">Records</span>
        </span>
        <Link
          className="rounded-xl border border-zinc-700 px-4 py-2 text-sm transition hover:border-brand-400 hover:text-brand-400"
          to="/iniciar-sesion"
        >
          Iniciar sesión
        </Link>
      </header>
      <section
        className="bg-cover bg-center"
        style={{
          backgroundImage:
            "radial-gradient(ellipse at 20% 30%,rgba(16,185,129,.25),transparent 55%),linear-gradient(90deg,rgba(4,8,6,.92),rgba(4,8,6,.25)),url('/dashboard-studio-hero.webp')",
        }}
      >
        <div className="max-w-6xl mx-auto px-6 py-24">
          <h1 className="animate-aparecer max-w-xl text-5xl md:text-6xl font-bold tracking-tight">
            Tu estudio creativo con{" "}
            <span className="bg-gradient-to-r from-brand-300 to-brand-600 bg-clip-text text-transparent">
              inteligencia artificial.
            </span>
          </h1>
          <p className="text-zinc-200 max-w-lg text-lg my-6">
            Crea karaoke, graba tus interpretaciones, produce videoclips y experimenta con efectos
            faciales de manera responsable.
          </p>
          <Link
            className="inline-block rounded-xl bg-brand-500 px-6 py-3 font-semibold text-zinc-950 shadow-[0_0_32px_-6px] shadow-brand-500/70 transition hover:bg-brand-400"
            to="/registro"
          >
            Crear cuenta
          </Link>
        </div>
      </section>
      <div className="max-w-6xl mx-auto grid sm:grid-cols-2 lg:grid-cols-4 gap-4 p-6">
        {[
          { Icon: Music, t: "Karaoke", d: "Separación de pistas y letras sincronizadas." },
          { Icon: Mic, t: "Grabación", d: "Graba voz y mezcla tu interpretación." },
          { Icon: Users, t: "Reemplazo facial", d: "Efectos con autorización y consentimiento." },
          {
            Icon: Video,
            t: "Videoclip",
            d: "Guiones, imágenes y animaciones a partir de tu música.",
          },
        ].map(({ Icon, t, d }) => (
          <article
            key={t}
            className="animate-aparecer rounded-2xl border border-zinc-800 bg-zinc-900/80 p-5 transition hover:-translate-y-1 hover:border-brand-700"
          >
            <Icon className="text-brand-400" />
            <h2 className="font-semibold mt-3">{t}</h2>
            <p className="text-zinc-400 text-sm mt-2">{d}</p>
          </article>
        ))}
      </div>
    </main>
  );
}
