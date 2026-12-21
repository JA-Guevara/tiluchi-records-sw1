/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_ORIGEN?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
