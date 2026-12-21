import 'dart:async';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';

import 'errores.dart';

/// Transferencias firmadas (subida y descarga directas, sin token).
class Transferencia {
  Transferencia(this._http);

  final http.Client _http;

  /// Sube [archivo] con `PUT` a una URL firmada e informa el avance (0 a 1).
  Future<void> subir(
    Uri url,
    File archivo,
    String tipoMime, {
    void Function(double avance)? alAvanzar,
  }) async {
    final total = await archivo.length();
    final solicitud = http.StreamedRequest('PUT', url)
      ..headers['Content-Type'] = tipoMime
      ..contentLength = total;
    var enviados = 0;
    final lectura = archivo.openRead().listen(
      (trozo) {
        enviados += trozo.length;
        solicitud.sink.add(trozo);
        if (total > 0) alAvanzar?.call(enviados / total);
      },
      onDone: () => solicitud.sink.close(),
      onError: (Object error) {
        solicitud.sink.addError(error);
        solicitud.sink.close();
      },
      cancelOnError: true,
    );
    try {
      final respuesta = await _http
          .send(solicitud)
          .timeout(const Duration(minutes: 10));
      await respuesta.stream.drain<void>();
      if (respuesta.statusCode < 200 || respuesta.statusCode >= 300) {
        throw ErrorApi(
          ErrorApi.tipoParaEstado(respuesta.statusCode),
          'El servidor rechazó la subida (${respuesta.statusCode}).',
          estadoHttp: respuesta.statusCode,
        );
      }
    } on SocketException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'Se cortó la conexión durante la subida.',
      );
    } on http.ClientException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'Se cortó la conexión durante la subida.',
      );
    } on TimeoutException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'La subida tardó demasiado.',
      );
    } finally {
      await lectura.cancel();
    }
  }

  /// Descarga una URL firmada a la carpeta temporal y devuelve el archivo.
  Future<File> descargar(
    Uri url,
    String nombreArchivo, {
    void Function(double avance)? alAvanzar,
  }) async {
    try {
      final respuesta = await _http.send(http.Request('GET', url));
      if (respuesta.statusCode != 200) {
        await respuesta.stream.drain<void>();
        throw ErrorApi(
          ErrorApi.tipoParaEstado(respuesta.statusCode),
          'No se pudo descargar el archivo (${respuesta.statusCode}).',
          estadoHttp: respuesta.statusCode,
        );
      }
      final carpeta = await getTemporaryDirectory();
      final destino = File('${carpeta.path}/${nombreSeguro(nombreArchivo)}');
      final salida = destino.openWrite();
      final total = respuesta.contentLength ?? 0;
      var recibidos = 0;
      await for (final trozo in respuesta.stream) {
        salida.add(trozo);
        recibidos += trozo.length;
        if (total > 0) alAvanzar?.call(recibidos / total);
      }
      await salida.close();
      return destino;
    } on SocketException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'Se cortó la conexión durante la descarga.',
      );
    } on http.ClientException {
      throw const ErrorApi(
        TipoErrorApi.sinConexion,
        'Se cortó la conexión durante la descarga.',
      );
    }
  }

  /// Evita rutas o caracteres no válidos en el nombre del archivo local.
  static String nombreSeguro(String nombre) {
    final limpio = nombre.replaceAll(RegExp(r'[\\/:*?"<>|\x00-\x1F]'), '_');
    return limpio.isEmpty ? 'archivo' : limpio;
  }
}
