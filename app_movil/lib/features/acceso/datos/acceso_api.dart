import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/sesion/sesion.dart';

class ResultadoIngreso {
  const ResultadoIngreso(this.tokenAcceso, this.usuario);
  final String tokenAcceso;
  final UsuarioSesion usuario;
}

/// Endpoints de `cuentas_acceso` que usa la app (RF-01 a RF-04, RF-07, RF-08).
class AccesoApi {
  AccesoApi(this._api);

  final ClienteApi _api;

  Future<ResultadoIngreso> iniciarSesion(
    String correo,
    String contrasena,
  ) async {
    final datos = await _api.post(
      '$prefijoApi/auth/sesion',
      cuerpo: {'correo': correo.trim(), 'contrasena': contrasena},
      autenticado: false,
    );
    return _resultado(datos);
  }

  Future<ResultadoIngreso> registrar(
    String correo,
    String contrasena, {
    String? nombre,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/auth/registro',
      cuerpo: {
        'correo': correo.trim(),
        'contrasena': contrasena,
        if (nombre != null && nombre.trim().isNotEmpty) 'nombre': nombre.trim(),
      },
      autenticado: false,
    );
    return _resultado(datos);
  }

  Future<void> solicitarRecuperacion(String correo) => _api.post(
    '$prefijoApi/auth/recuperar',
    cuerpo: {'correo': correo.trim()},
    autenticado: false,
  );

  Future<void> restablecer(String token, String nuevaContrasena) => _api.post(
    '$prefijoApi/auth/restablecer',
    cuerpo: {'token': token.trim(), 'nueva_contrasena': nuevaContrasena},
    autenticado: false,
  );

  /// Recupera la sesión guardada: renueva el acceso y pide el perfil.
  Future<ResultadoIngreso?> restaurar() async {
    if (!await _api.renovar()) return null;
    final perfil = await _api.get('$prefijoApi/usuarios/me');
    final token = _api.sesion.tokenAcceso;
    if (perfil is! Map<String, dynamic> || token == null) return null;
    return ResultadoIngreso(token, UsuarioSesion.desdeJson(perfil));
  }

  /// Cierra la sesión de este dispositivo en el servidor (RF-08).
  Future<void> cerrarSesion() async {
    try {
      await _api.delete('$prefijoApi/auth/sesion');
    } on ErrorApi {
      // Sin red o sesión ya vencida: igual se cierra en el dispositivo.
    }
  }

  /// Comprueba que la dirección responda como backend de TiluchiRecords.
  Future<String> probarServidor() async {
    final datos = await _api.get('/salud');
    if (datos is Map<String, dynamic> &&
        datos['servicio'] == 'tiluchi-backend') {
      final entorno = datos['entorno'] ?? 'desconocido';
      return 'Conectado al backend de TiluchiRecords (entorno: $entorno).';
    }
    throw const ErrorApi(
      TipoErrorApi.respuestaInvalida,
      'Esa dirección responde, pero no es el backend de TiluchiRecords.',
    );
  }

  static ResultadoIngreso _resultado(Object? datos) {
    if (datos is Map<String, dynamic> &&
        datos['access_token'] is String &&
        datos['usuario'] is Map<String, dynamic>) {
      return ResultadoIngreso(
        datos['access_token'] as String,
        UsuarioSesion.desdeJson(datos['usuario'] as Map<String, dynamic>),
      );
    }
    throw const ErrorApi(
      TipoErrorApi.respuestaInvalida,
      'El servidor no devolvió la sesión.',
    );
  }
}
