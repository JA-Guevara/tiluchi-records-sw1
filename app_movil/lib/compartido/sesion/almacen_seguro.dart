import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Persistencia cifrada (RNF-M02): solo la dirección del servidor y el
/// token de renovación. El token de acceso nunca se guarda en disco.
abstract class AlmacenSeguro {
  Future<String?> leerServidor();
  Future<void> guardarServidor(String url);
  Future<String?> leerRenovacion();
  Future<void> guardarRenovacion(String? token);
}

class AlmacenSeguroDispositivo implements AlmacenSeguro {
  AlmacenSeguroDispositivo([FlutterSecureStorage? almacen])
    : _almacen = almacen ?? const FlutterSecureStorage();

  static const _claveServidor = 'tiluchi.servidor';
  static const _claveRenovacion = 'tiluchi.renovacion';

  final FlutterSecureStorage _almacen;

  @override
  Future<String?> leerServidor() => _almacen.read(key: _claveServidor);

  @override
  Future<void> guardarServidor(String url) =>
      _almacen.write(key: _claveServidor, value: url);

  @override
  Future<String?> leerRenovacion() => _almacen.read(key: _claveRenovacion);

  @override
  Future<void> guardarRenovacion(String? token) => token == null
      ? _almacen.delete(key: _claveRenovacion)
      : _almacen.write(key: _claveRenovacion, value: token);
}

/// Implementación en memoria para pruebas.
class AlmacenSeguroMemoria implements AlmacenSeguro {
  String? servidor;
  String? renovacion;

  @override
  Future<String?> leerServidor() async => servidor;

  @override
  Future<void> guardarServidor(String url) async => servidor = url;

  @override
  Future<String?> leerRenovacion() async => renovacion;

  @override
  Future<void> guardarRenovacion(String? token) async => renovacion = token;
}
