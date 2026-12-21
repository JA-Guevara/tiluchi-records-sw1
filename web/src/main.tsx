import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider } from "react-router/dom";
import { Proveedores } from "@/app/Proveedores";
import { crearRouter } from "@/app/router";
import "./index.css";

try {
  document.documentElement.classList.toggle(
    "dark",
    localStorage.getItem("tiluchi-tema") !== "light",
  );
} catch {
  /* Storage may be unavailable. */
}
const raiz = document.getElementById("raiz");
if (!raiz) throw new Error("Falta el elemento #raiz en index.html");

createRoot(raiz).render(
  <StrictMode>
    <Proveedores>
      <RouterProvider router={crearRouter()} />
    </Proveedores>
  </StrictMode>,
);
