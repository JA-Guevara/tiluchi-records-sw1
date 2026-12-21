import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/sesion/sesion.dart';

/// Perfil, cambio de contraseña y eliminación de cuenta (RF-05, RF-06, RF-10).
class PerfilApi {
  PerfilApi(this._api);

  final ClienteApi _api;

  Future<UsuarioSesion> obtener() async {
    final datos = await _api.get('$prefijoApi/usuarios/me');
    if (datos is! Map<String, dynamic>) throw _invalida();
    return UsuarioSesion.desdeJson(datos);
  }

  Future<UsuarioSesion> actualizar({String? nombre, String? telefono}) async {
    final cuerpo = <String, Object?>{};
    if (nombre != null) cuerpo['nombre'] = nombre.trim();
    if (telefono != null) cuerpo['telefono'] = telefono.trim();
    final datos = await _api.patch('$prefijoApi/usuarios/me', cuerpo: cuerpo);
    if (datos is! Map<String, dynamic>) throw _invalida();
    return UsuarioSesion.desdeJson(datos);
  }

  Future<void> cambiarContrasena(String actual, String nueva) => _api.patch(
    '$prefijoApi/usuarios/me/password',
    cuerpo: {'contrasena_actual': actual, 'nueva_contrasena': nueva},
  );

  /// Cierra la sesión en todos los dispositivos (RF-08).
  Future<void> cerrarTodasLasSesiones() =>
      _api.delete('$prefijoApi/auth/sesiones');

  Future<void> eliminarCuenta(String contrasena) => _api.delete(
    '$prefijoApi/usuarios/me',
    cuerpo: {'contrasena_actual': contrasena, 'confirmar': true},
  );

  static ErrorApi _invalida() => const ErrorApi(
    TipoErrorApi.respuestaInvalida,
    'El servidor devolvió un perfil inválido.',
  );
}
