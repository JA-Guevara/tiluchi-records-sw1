/** Une clases de Tailwind ignorando las vacías. */
export function cn(...valores: Array<string | false | null | undefined>): string {
  return valores.filter(Boolean).join(" ");
}
