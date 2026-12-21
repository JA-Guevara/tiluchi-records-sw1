import type { components } from "./esquema";
export type Dto<K extends keyof components["schemas"]> = components["schemas"][K];
