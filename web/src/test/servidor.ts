import { setupServer } from "msw/node";

/** API simulada con MSW: cada prueba agrega sus respuestas con servidorPruebas.use(...). */
export const servidorPruebas = setupServer();
