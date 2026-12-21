/** Errores del backend: siempre llegan como {codigo, mensaje} (shared/presentation/errores_http.py). */
export class ErrorApi extends Error {
  readonly estado: number;
  readonly codigo: string;

  constructor(estado: number, codigo: string, mensaje: string) {
    super(mensaje);
    this.name = "ErrorApi";
    this.estado = estado;
    this.codigo = codigo;
  }
}

/** Textos propios para los códigos que el usuario puede resolver. */
const TEXTOS: Record<string, string> = {
  RED: "No se pudo conectar con el servidor. Revisa tu conexión.",
  AUTH_REQUIRED: "Tu sesión terminó. Vuelve a iniciar sesión.",
  ACCOUNT_BLOCKED: "Tu cuenta está bloqueada. Contacta al administrador.",
  PASSWORD_TOO_LONG: "La contraseña es demasiado larga (máximo 72 caracteres).",
  AI_UNREACHABLE: "La IA local está apagada. El proceso empezará cuando se encienda.",
  AI_CONTENT_REJECTED: "El modelo rechazó el contenido por la política de uso.",
  FFMPEG_NOT_AVAILABLE: "El servidor no tiene FFmpeg disponible.",
  VALIDACION: "Revisa los datos del formulario.",
};

export function errorDesdeCuerpo(estado: number, cuerpo: unknown): ErrorApi {
  if (cuerpo && typeof cuerpo === "object") {
    const datos = cuerpo as Record<string, unknown>;
    if (typeof datos.codigo === "string") {
      return new ErrorApi(
        estado,
        datos.codigo,
        typeof datos.mensaje === "string" ? datos.mensaje : "",
      );
    }
    // 422 de validación de FastAPI/Pydantic: {"detail": [...]}
    if (Array.isArray(datos.detail))
      return new ErrorApi(estado, "VALIDACION", TEXTOS.VALIDACION ?? "");
  }
  return new ErrorApi(estado, `HTTP_${estado}`, "No se pudo completar la acción.");
}

/** Para respuestas leídas con fetch directo (por ejemplo, el avance en vivo). */
export async function errorDesdeRespuesta(respuesta: Response): Promise<ErrorApi> {
  let cuerpo: unknown = null;
  try {
    cuerpo = await respuesta.json();
  } catch {
    // cuerpo vacío o no JSON
  }
  return errorDesdeCuerpo(respuesta.status, cuerpo);
}

export function mensajeParaUsuario(error: unknown): string {
  if (error instanceof ErrorApi)
    return TEXTOS[error.codigo] ?? (error.message || "No se pudo completar la acción.");
  return "Ocurrió un error inesperado.";
}
