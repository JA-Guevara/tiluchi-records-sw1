import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../dominio/aviso.dart';

/// Bandeja de avisos, preferencias y pruebas (`notificaciones`, RF-64).
class NotificacionesApi {
  NotificacionesApi(this._api);

  final ClienteApi _api;

  Future<List<Aviso>> listar({
    bool soloNoLeidas = false,
    int limite = 50,
  }) async {
    final datos = await _api.get(
      '$prefijoApi/notificaciones',
      consulta: {'solo_no_leidas': soloNoLeidas, 'limite': limite},
    );
    if (datos is! List) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor devolvió una bandeja inválida.',
      );
    }
    return [
      for (final item in datos) Aviso.desdeJson(item as Map<String, dynamic>),
    ];
  }

  Future<int> contarNoLeidas() async {
    final datos = await _api.get(
      '$prefijoApi/notificaciones/no-leidas/cantidad',
    );
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor devolvió un conteo inválido.',
      );
    }
    return (datos['cantidad'] as num?)?.toInt() ?? 0;
  }

  Future<void> marcarLeido(String id) =>
      _api.patch('$prefijoApi/notificaciones/$id/leer');

  Future<int> marcarTodasLeidas() async {
    final datos = await _api.post('$prefijoApi/notificaciones/leer-todas');
    if (datos is Map<String, dynamic>) {
      return (datos['marcados'] as num?)?.toInt() ?? 0;
    }
    return 0;
  }

  Future<PreferenciasAvisos> obtenerPreferencias() async {
    final datos = await _api.get('$prefijoApi/notificaciones/preferencias');
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor devolvió preferencias inválidas.',
      );
    }
    return PreferenciasAvisos.desdeJson(datos);
  }

  Future<PreferenciasAvisos> guardarPreferencias(
    PreferenciasAvisos preferencias,
  ) async {
    final datos = await _api.put(
      '$prefijoApi/notificaciones/preferencias',
      cuerpo: preferencias.aJson(),
    );
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor devolvió preferencias inválidas.',
      );
    }
    return PreferenciasAvisos.desdeJson(datos);
  }

  Future<void> enviarPrueba() => _api.post('$prefijoApi/notificaciones/prueba');

  Future<void> registrarDispositivoFcm(String token, {String? nombre}) =>
      _api.post(
        '$prefijoApi/notificaciones/dispositivos',
        cuerpo: {
          'canal': 'FCM',
          'destino': token,
          'plataforma': 'android',
          if (nombre != null && nombre.trim().isNotEmpty)
            'nombre': nombre.trim(),
        },
      );

  Future<void> darDeBajaDispositivo(String destino) => _api.post(
    '$prefijoApi/notificaciones/dispositivos/baja',
    cuerpo: {'destino': destino},
  );
}
