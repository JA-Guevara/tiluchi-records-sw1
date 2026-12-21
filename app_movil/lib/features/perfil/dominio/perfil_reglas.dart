/// Reglas puras del dominio de perfil (Dart puro, sin Flutter ni red).
final RegExp _telefonoValido = RegExp(r'^[0-9+()\-\s]{0,30}$');

/// Valida un número telefónico opcional; devuelve mensaje de error o `null`.
String? validarTelefonoPerfil(String? valor) {
  if (valor == null) return null;
  final limpio = valor.trim();
  if (limpio.isEmpty) return null;
  if (!_telefonoValido.hasMatch(limpio)) {
    return 'Solo números, +, -, paréntesis y espacios (máx. 30 caracteres).';
  }
  return null;
}

/// Valida la política mínima de contraseña del backend (8+ caracteres, letras y números).
String? validarNuevaContrasena(String? valor) {
  if (valor == null || valor.length < 8) {
    return 'Al menos 8 caracteres.';
  }
  final tieneLetra = RegExp(r'[A-Za-z]').hasMatch(valor);
  final tieneDigito = RegExp(r'[0-9]').hasMatch(valor);
  if (!tieneLetra || !tieneDigito) {
    return 'Debe incluir letras y números.';
  }
  return null;
}
