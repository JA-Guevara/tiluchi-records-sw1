/// Reglas puras de los formularios de acceso (mismas que el backend).
library;

const int longitudMinimaContrasena = 8;

String? validarCorreo(String? valor) {
  final texto = valor?.trim() ?? '';
  if (texto.isEmpty) return 'Ingresa tu correo.';
  if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(texto)) {
    return 'El correo no es válido.';
  }
  return null;
}

String? validarContrasenaIngreso(String? valor) =>
    (valor == null || valor.isEmpty) ? 'Ingresa tu contraseña.' : null;

String? validarContrasenaNueva(String? valor) {
  if (valor == null || valor.isEmpty) return 'Ingresa una contraseña.';
  if (valor.length < longitudMinimaContrasena) {
    return 'Debe tener al menos $longitudMinimaContrasena caracteres.';
  }
  if (valor.length > 128) return 'Es demasiado larga.';
  return null;
}

String? validarServidor(String? valor) {
  final texto = valor?.trim() ?? '';
  if (texto.isEmpty) return 'Ingresa la dirección del servidor.';
  final conEsquema = texto.startsWith('http') ? texto : 'http://$texto';
  final uri = Uri.tryParse(conEsquema);
  if (uri == null || uri.host.isEmpty) return 'La dirección no es válida.';
  return null;
}
