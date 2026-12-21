import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../sesion/sesion.dart';
import 'errores.dart';

/// Prefijo de la API REST del backend FastAPI.
const String prefijoApi = '/api/v1';

/// Nombre de la cookie `httpOnly` con la que el backend entrega la renovación.
const String cookieRenovacion = 'tiluchi_refresh_token';

const Duration _tiempoMaximo = Duration(seconds: 30);

/// Único punto de la app que habla HTTP con el backend (RNF-M09).
///
/// - Agrega `Authorization: Bearer` con el token en memoria.
/// - Ante un 401 renueva la sesión una sola vez y repite la solicitud.
/// - El backend entrega la renovación en una cookie `httpOnly` limitada a
///   `/api/v1/auth`. La app la lee de `Set-Cookie`, la guarda cifrada y la
///   reenvía solo a esas rutas, igual que haría un navegador.
class ClienteApi {
  ClienteApi(this.sesion, {http.Client? cliente})
    : _http = cliente ?? http.Client();

  final Sesion sesion;
  final http.Client _http;
  Future<bool>? _renovando;

  String get _base {
    final servidor = sesion.servidor;
    if (servidor == null) {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'Configura primero la dirección del servidor.',
      );
    }
    return servidor;
  }

  Uri uri(String ruta, [Map<String, Object?>? consulta]) {
    final parametros = <String, String>{
      for (final entrada in (consulta ?? const {}).entries)
        if (entrada.value != null) entrada.key: '${entrada.value}',
    };
    final base = Uri.parse('$_base$ruta');
    return parametros.isEmpty
        ? base
        : base.replace(queryParameters: parametros);
  }

  Future<Object?> get(String ruta, {Map<String, Object?>? consulta}) =>
      enviar('GET', ruta, consulta: consulta);

  Future<Object?> post(
    String ruta, {
    Object? cuerpo,
    bool autenticado = true,
  }) => enviar('POST', ruta, cuerpo: cuerpo, autenticado: autenticado);

  Future<Object?> patch(String ruta, {Object? cuerpo}) =>
      enviar('PATCH', ruta, cuerpo: cuerpo);

  Future<Object?> put(String ruta, {Object? cuerpo}) =>
      enviar('PUT', ruta, cuerpo: cuerpo);

  Future<Object?> delete(String ruta, {Object? cuerpo}) =>
      enviar('DELETE', ruta, cuerpo: cuerpo);

  /// Envía una solicitud JSON y devuelve el cuerpo decodificado (o `null`).
  Future<Object?> enviar(
    String metodo,
    String ruta, {
    Object? cuerpo,
    Map<String, Object?>? consulta,
    bool autenticado = true,
  }) async {
    var respuesta = await _ejecutar(
      metodo,
      ruta,
      cuerpo: cuerpo,
      consulta: consulta,
      autenticado: autenticado,
    );
    if (respuesta.statusCode == 401 && autenticado && !_esRutaAuth(ruta)) {
      if (await renovar()) {
        respuesta = await _ejecutar(
          metodo,
          ruta,
          cuerpo: cuerpo,
          consulta: consulta,
          autenticado: autenticado,
        );
      }
    }
    final datos = _decodificar(respuesta);
    if (respuesta.statusCode >= 200 && respuesta.statusCode < 300) {
      return datos;
    }
    if (respuesta.statusCode == 401 && autenticado && !_esRutaAuth(ruta)) {
      await sesion.cerrar();
    }
    throw ErrorApi.desdeRespuesta(respuesta.statusCode, datos);
  }

  Future<http.Response> _ejecutar(
    String metodo,
    String ruta, {
    Object? cuerpo,
    Map<String, Object?>? consulta,
    required bool autenticado,
  }) async {
    final solicitud = http.Request(metodo, uri(ruta, consulta));
    solicitud.headers.addAll(_cabeceras(ruta, autenticado: autenticado));
    if (cuerpo != null) {
      solicitud.headers['Content-Type'] = 'application/json';
      solicitud.body = jsonEncode(cuerpo);
    }
    try {
      final enviado = await _http.send(solicitud).timeout(_tiempoMaximo);
      final respuesta = await http.Response.fromStream(enviado);
      await _capturarRenovacion(ruta, respuesta.headers);
      return respuesta;
    } on SocketException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'No se pudo conectar con el servidor. Revisa la dirección y tu red.',
      );
    } on TimeoutException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'El servidor tardó demasiado en responder.',
      );
    } on http.ClientException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'Se perdió la conexión con el servidor.',
      );
    }
  }

  Map<String, String> _cabeceras(String ruta, {required bool autenticado}) {
    final cabeceras = <String, String>{'Accept': 'application/json'};
    final token = sesion.tokenAcceso;
    if (autenticado && token != null) {
      cabeceras['Authorization'] = 'Bearer $token';
    }
    if (_esRutaAuth(ruta) && sesion.tieneRenovacion) {
      cabeceras['Cookie'] = '$cookieRenovacion=${sesion.renovacion}';
    }
    return cabeceras;
  }

  /// Renueva el token de acceso usando la renovación guardada.
  /// Varias llamadas simultáneas comparten la misma renovación.
  Future<bool> renovar() {
    return _renovando ??= _renovarUnaVez().whenComplete(
      () => _renovando = null,
    );
  }

  Future<bool> _renovarUnaVez() async {
    if (!sesion.tieneRenovacion) return false;
    try {
      final respuesta = await _ejecutar(
        'POST',
        '$prefijoApi/auth/renovar',
        autenticado: false,
      );
      if (respuesta.statusCode != 200) return false;
      final datos = _decodificar(respuesta);
      if (datos is Map<String, dynamic> && datos['access_token'] is String) {
        sesion.actualizarAcceso(datos['access_token'] as String);
        return true;
      }
      return false;
    } on ErrorApi {
      return false;
    }
  }

  Future<void> _capturarRenovacion(
    String ruta,
    Map<String, String> cabeceras,
  ) async {
    if (!_esRutaAuth(ruta) && !ruta.startsWith('$prefijoApi/usuarios/me')) {
      return;
    }
    final valor = extraerCookieRenovacion(cabeceras['set-cookie']);
    if (valor == null) return;
    await sesion.guardarRenovacion(valor.isEmpty ? null : valor);
  }

  /// Devuelve el valor de la cookie de renovación en un `Set-Cookie`,
  /// `''` si el servidor la borró y `null` si no viene.
  static String? extraerCookieRenovacion(String? setCookie) {
    if (setCookie == null || setCookie.isEmpty) return null;
    final coincidencia = RegExp(
      '$cookieRenovacion=("?)([^";,\\s]*)\\1',
    ).firstMatch(setCookie);
    if (coincidencia == null) return null;
    final valor = coincidencia.group(2) ?? '';
    final borrada = RegExp(
      '$cookieRenovacion=[^,]*?(max-age=0|expires=thu, 01 jan 1970)',
      caseSensitive: false,
    ).hasMatch(setCookie);
    return borrada ? '' : valor;
  }

  /// Abre un flujo (SSE) autenticado. Renueva una vez si recibe 401.
  Future<http.StreamedResponse> abrirFlujo(
    String ruta, {
    Map<String, Object?>? consulta,
    String metodo = 'GET',
    Object? cuerpo,
  }) async {
    Future<http.StreamedResponse> abrir() {
      final solicitud = http.Request(metodo, uri(ruta, consulta));
      solicitud.headers.addAll(_cabeceras(ruta, autenticado: true));
      solicitud.headers['Accept'] = 'text/event-stream';
      if (cuerpo != null) {
        solicitud.headers['Content-Type'] = 'application/json';
        solicitud.body = jsonEncode(cuerpo);
      }
      return _http.send(solicitud);
    }

    try {
      var respuesta = await abrir();
      if (respuesta.statusCode == 401 && await renovar()) {
        await respuesta.stream.drain<void>();
        respuesta = await abrir();
      }
      if (respuesta.statusCode != 200) {
        final texto = await respuesta.stream.bytesToString();
        Object? datos;
        try {
          datos = jsonDecode(texto);
        } on FormatException {
          datos = null;
        }
        throw ErrorApi.desdeRespuesta(respuesta.statusCode, datos);
      }
      return respuesta;
    } on SocketException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'No se pudo abrir la conexión en vivo.',
      );
    } on http.ClientException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'Se perdió la conexión en vivo.',
      );
    }
  }

  /// Las URL firmadas pueden venir con `localhost` (el backend no conoce la IP
  /// con la que el celular lo ve). Si apuntan a la API, se reescriben con el
  /// servidor configurado; si son externas (S3), se usan tal cual.
  Uri urlFirmada(String url) {
    final base = Uri.parse(_base);
    final destino = Uri.parse(url);
    if (!destino.hasScheme) {
      return base.resolveUri(destino);
    }
    final esLocal =
        destino.host == 'localhost' ||
        destino.host == '127.0.0.1' ||
        destino.host == '0.0.0.0';
    if (esLocal && destino.path.startsWith('$prefijoApi/')) {
      return base.replace(path: destino.path, query: destino.query);
    }
    return destino;
  }

  /// Cliente HTTP subyacente para transferencias firmadas (sin token).
  http.Client get transporte => _http;

  void cerrar() => _http.close();

  static bool _esRutaAuth(String ruta) => ruta.startsWith('$prefijoApi/auth/');

  static Object? _decodificar(http.Response respuesta) {
    if (respuesta.bodyBytes.isEmpty) return null;
    try {
      return jsonDecode(utf8.decode(respuesta.bodyBytes));
    } on FormatException {
      if (respuesta.statusCode >= 200 && respuesta.statusCode < 300) {
        throw const ErrorApi(
          TipoErrorApi.respuestaInvalida,
          'El servidor respondió en un formato inesperado.',
        );
      }
      return null;
    }
  }
}
