/// Errores de la API con el formato del backend: `{"codigo": ..., "mensaje": ...}`.
enum TipoErrorApi {
  sinConexion,
  noAutorizado,
  prohibido,
  noEncontrado,
  conflicto,
  datosInvalidos,
  limiteSolicitudes,
  respuestaInvalida,
  servidor,
}

class ErrorApi implements Exception {
  const ErrorApi(this.tipo, this.mensaje, {this.codigo, this.estadoHttp});

  final TipoErrorApi tipo;
  final String mensaje;

  /// Código de dominio del backend, por ejemplo `INVALID_CREDENTIALS`.
  final String? codigo;
  final int? estadoHttp;

  bool get esSinConexion => tipo == TipoErrorApi.sinConexion;

  @override
  String toString() => mensaje;

  static TipoErrorApi tipoParaEstado(int estado) {
    if (estado == 401) return TipoErrorApi.noAutorizado;
    if (estado == 403) return TipoErrorApi.prohibido;
    if (estado == 404) return TipoErrorApi.noEncontrado;
    if (estado == 409) return TipoErrorApi.conflicto;
    if (estado == 400 || estado == 413 || estado == 422) {
      return TipoErrorApi.datosInvalidos;
    }
    if (estado == 429) return TipoErrorApi.limiteSolicitudes;
    return TipoErrorApi.servidor;
  }

  /// Construye el error a partir del cuerpo JSON ya decodificado.
  /// Acepta el formato de dominio y el de validación de FastAPI (`detail`).
  factory ErrorApi.desdeRespuesta(int estado, Object? cuerpo) {
    final tipo = tipoParaEstado(estado);
    if (cuerpo is Map<String, dynamic>) {
      final mensaje = cuerpo['mensaje'];
      final codigo = cuerpo['codigo'];
      if (mensaje is String && mensaje.isNotEmpty) {
        return ErrorApi(
          tipo,
          mensaje,
          codigo: codigo is String ? codigo : null,
          estadoHttp: estado,
        );
      }
      final detalle = cuerpo['detail'];
      if (detalle is String && detalle.isNotEmpty) {
        return ErrorApi(tipo, detalle, estadoHttp: estado);
      }
      if (detalle is List && detalle.isNotEmpty) {
        final primero = detalle.first;
        if (primero is Map && primero['msg'] is String) {
          return ErrorApi(
            tipo,
            'Datos inválidos: ${primero['msg']}',
            estadoHttp: estado,
          );
        }
      }
    }
    return ErrorApi(tipo, _mensajePorDefecto(tipo), estadoHttp: estado);
  }

  static String _mensajePorDefecto(TipoErrorApi tipo) => switch (tipo) {
    TipoErrorApi.sinConexion => 'No hay conexión con el servidor.',
    TipoErrorApi.noAutorizado => 'Tu sesión terminó. Vuelve a iniciar sesión.',
    TipoErrorApi.prohibido => 'No tienes permiso para esta acción.',
    TipoErrorApi.noEncontrado => 'No se encontró lo que buscabas.',
    TipoErrorApi.conflicto => 'La acción no es posible en el estado actual.',
    TipoErrorApi.datosInvalidos => 'Revisa los datos ingresados.',
    TipoErrorApi.limiteSolicitudes =>
      'Demasiados intentos. Espera un momento y vuelve a probar.',
    TipoErrorApi.respuestaInvalida => 'El servidor respondió algo inesperado.',
    TipoErrorApi.servidor => 'El servidor tuvo un problema. Intenta de nuevo.',
  };
}
