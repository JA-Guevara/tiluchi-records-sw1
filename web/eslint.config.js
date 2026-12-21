import js from "@eslint/js";
import { defineConfig, globalIgnores } from "eslint/config";
import reactHooks from "eslint-plugin-react-hooks";
import globals from "globals";
import tseslint from "typescript-eslint";

// Reglas de arquitectura (equivalen a import-linter del backend; también las vigila src/arquitectura.test.ts)
const otraFeatureSoloPorIndex = {
  group: ["@/features/*/*"],
  message: "Importa otra feature solo por su index.ts: @/features/<nombre>.",
};

export default defineConfig([
  globalIgnores([
    "dist",
    "openapi",
    "src/shared/api/esquema.d.ts",
    "playwright-report",
    "test-results",
  ]),
  {
    files: ["**/*.{ts,tsx}"],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactHooks.configs.flat.recommended,
    ],
    languageOptions: { globals: globals.browser },
    rules: {
      "no-restricted-imports": ["error", { patterns: [otraFeatureSoloPorIndex] }],
    },
  },
  {
    files: ["src/shared/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["@/features", "@/features/**", "@/app", "@/app/**"],
              message: "shared/ es técnico: no depende de features ni de app.",
            },
          ],
        },
      ],
    },
  },
  {
    files: ["src/features/*/model/**/*.ts"],
    ignores: ["**/*.test.ts"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: ["react", "react-dom", "react-router", "openapi-fetch"],
          patterns: [
            otraFeatureSoloPorIndex,
            {
              group: ["@tanstack/*", "@/shared/api", "@/shared/api/*", "../api", "../api/*"],
              message: "model/ es TypeScript puro: sin React ni API.",
            },
          ],
        },
      ],
    },
  },
  {
    files: ["src/features/*/pages/**/*.tsx", "src/features/*/components/**/*.tsx"],
    ignores: ["**/*.test.tsx"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: ["openapi-fetch"],
          patterns: [
            otraFeatureSoloPorIndex,
            {
              group: ["@/shared/api/cliente", "@/shared/api/sse"],
              message: "Las pantallas usan los hooks de ../api/, no el cliente.",
            },
          ],
        },
      ],
      "no-restricted-globals": [
        "error",
        { name: "fetch", message: "Las pantallas no llaman a fetch: usa ../api/." },
      ],
    },
  },
  {
    files: ["*.config.{js,ts}", "scripts/**/*.mjs", "tests/e2e/**/*.ts"],
    languageOptions: { globals: globals.node },
  },
]);
