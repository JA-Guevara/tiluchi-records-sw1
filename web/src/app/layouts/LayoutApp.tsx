import { useState } from "react";
import { NavLink, Outlet } from "react-router";
import { useSesion } from "@/features/cuentas";
import { BotonGuia } from "@/features/ayuda";
import { BurbujaAsistente } from "@/features/asistente";
import { BandejaAvisos, BotonPushHeader, desactivarPush } from "@/features/notificaciones";
import { Boton } from "@/shared/ui";
import { PaletaComandos } from "../components/PaletaComandos";
import {
  LayoutDashboard,
  FolderOpen,
  Sparkles,
  BookOpen,
  User,
  Shield,
  LogOut,
  Sun,
  Moon,
  Menu,
} from "lucide-react";
const enlacesBase = [
  { a: "/panel", texto: "Panel", Icon: LayoutDashboard },
  { a: "/proyectos", texto: "Proyectos", Icon: FolderOpen },
  { a: "/asistente", texto: "Asistente", Icon: Sparkles },
  { a: "/ayuda", texto: "Ayuda", Icon: BookOpen },
  { a: "/perfil", texto: "Perfil", Icon: User },
];
export function LayoutApp() {
  const { usuario, salir } = useSesion();
  const [movil, setMovil] = useState(false);
  const [oscuro, setOscuro] = useState(() => document.documentElement.classList.contains("dark"));
  const enlaces =
    usuario?.rol === "ADMIN"
      ? [...enlacesBase, { a: "/administracion", texto: "Administración", Icon: Shield }]
      : enlacesBase;
  return (
    <div className="min-h-screen bg-zinc-50 text-zinc-900 dark:bg-zinc-950 dark:text-zinc-100 md:pl-64">
      <aside
        className={
          "fixed z-40 inset-y-0 left-0 w-64 border-r border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 bg-gradient-to-b dark:from-brand-950 dark:via-zinc-950 dark:to-zinc-950 p-5 flex flex-col " +
          (movil ? "flex" : "hidden md:flex")
        }
      >
        <NavLink
          to="/panel"
          onClick={() => setMovil(false)}
          className="flex items-center gap-2 mb-8"
        >
          <img
            className="h-10 w-10 object-contain rounded-md"
            src="/Logo_TiluchiRecords.png"
            alt=""
          />
          <span className="text-xl font-bold">
            Tiluchi<span className="text-brand-600 dark:text-brand-400">Records</span>
          </span>
        </NavLink>
        <nav className="space-y-1" aria-label="Navegación principal">
          {enlaces.map(({ a, texto, Icon }) => (
            <NavLink
              key={a}
              to={a}
              onClick={() => setMovil(false)}
              className={({ isActive }) =>
                "relative flex items-center gap-3 px-3 py-3 rounded-xl text-sm transition " +
                (isActive
                  ? "bg-brand-50 text-brand-700 font-semibold dark:bg-brand-500/10 dark:text-brand-400 before:absolute before:left-0 before:top-2 before:bottom-2 before:w-1 before:rounded-full before:bg-brand-500"
                  : "text-zinc-600 dark:text-zinc-400 hover:bg-zinc-100 hover:text-zinc-900 dark:hover:bg-zinc-900 dark:hover:text-zinc-100")
              }
            >
              <Icon size={19} />
              {texto}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto border-t border-zinc-200 dark:border-zinc-700 pt-4 space-y-3">
          <div>
            <p className="font-semibold truncate">{usuario?.nombre ?? usuario?.correo}</p>
            <p className="text-xs text-zinc-500 truncate">{usuario?.correo}</p>
          </div>
          <Boton
            variante="secundario"
            className="w-full flex items-center gap-2"
            onClick={() => void desactivarPush().finally(() => salir())}
          >
            <LogOut size={16} /> Cerrar sesión
          </Boton>
        </div>
      </aside>
      <header className="sticky top-0 z-20 h-16 flex justify-between md:justify-end items-center gap-3 border-b border-zinc-200 dark:border-zinc-800 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-md px-5">
        <button className="md:hidden" aria-label="Abrir menú" onClick={() => setMovil(!movil)}>
          <Menu />
        </button>
        <div className="flex gap-2 sm:gap-3 items-center">
          <PaletaComandos />
          <BotonGuia />
          <BandejaAvisos />
          <BotonPushHeader />
          <Boton
            variante="secundario"
            aria-label="Cambiar tema"
            onClick={() => {
              const siguiente = !oscuro;
              document.documentElement.classList.toggle("dark", siguiente);
              localStorage.setItem("tiluchi-tema", siguiente ? "dark" : "light");
              setOscuro(siguiente);
            }}
          >
            {oscuro ? <Sun size={17} /> : <Moon size={17} />}
          </Boton>
        </div>
      </header>
      {movil && (
        <button
          aria-label="Cerrar menú"
          className="fixed inset-0 z-30 bg-black/50 backdrop-blur-sm md:hidden"
          onClick={() => setMovil(false)}
        />
      )}
      <main className="animate-aparecer p-4 sm:p-6 lg:p-8 pb-24 max-w-[1600px] mx-auto">
        <Outlet />
      </main>
      <BurbujaAsistente />
    </div>
  );
}
