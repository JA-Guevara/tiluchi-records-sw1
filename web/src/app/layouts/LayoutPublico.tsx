import { Link, Outlet } from "react-router";
export function LayoutPublico() {
  return (
    <main
      className="flex min-h-screen items-center justify-center p-5 bg-zinc-950 bg-cover bg-center"
      style={{
        backgroundImage:
          "radial-gradient(ellipse at top,rgba(16,185,129,.28),transparent 60%),linear-gradient(90deg,rgba(4,8,6,.88),rgba(4,8,6,.55)),url('/auth-studio-dark.webp')",
      }}
    >
      <div className="w-full max-w-md animate-aparecer">
        <Link to="/bienvenida" className="mb-6 block text-center text-3xl font-bold text-white">
          Tiluchi<span className="text-brand-400">Records</span>
        </Link>
        <div className="text-zinc-900 dark:text-zinc-100">
          <Outlet />
        </div>
      </div>
    </main>
  );
}
