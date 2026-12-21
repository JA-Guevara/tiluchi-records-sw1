import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";
import { servidorPruebas } from "./servidor";

beforeAll(() => servidorPruebas.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  servidorPruebas.resetHandlers();
  cleanup();
});
afterAll(() => servidorPruebas.close());
