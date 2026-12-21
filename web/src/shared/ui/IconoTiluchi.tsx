import type { SVGProps } from "react";

/**
 * Mascota vectorial original de TiluchiRecords: un pájaro Tiluchi (hornero cruceño)
 * estilizado con acentos de estudio musical.
 */
export function IconoTiluchi({
  size = 28,
  className,
  ...resto
}: SVGProps<SVGSVGElement> & { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      aria-hidden="true"
      className={className}
      {...resto}
    >
      {/* Cuerpo estilizado en arco musical */}
      <path
        d="M11 33C11 21.5 18.8 13 28.5 13C33 13 36.2 15.6 36.8 19.6L42 21.3L36.5 23.6C35.4 31.3 29.2 37 20.5 37H14.5L9 40.5L11 33Z"
        fill="currentColor"
        fillOpacity="0.95"
      />
      {/* Ala en forma de onda sonora */}
      <path
        d="M16.5 29.5C19.5 24 25.5 22 31 23.8C27.5 29.5 22 32.2 16.5 29.5Z"
        fill="#06170f"
        fillOpacity="0.28"
      />
      {/* Notas / ondas sutiles sobre la cresta */}
      <path
        d="M20 11.5C22.2 9.2 25.4 8.4 28.4 9"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeOpacity="0.7"
      />
      {/* Ojo expresivo */}
      <circle cx="30.5" cy="19.2" r="2.1" fill="#06170f" />
      <circle cx="31.2" cy="18.6" r="0.75" fill="#ecfdf5" />
    </svg>
  );
}
