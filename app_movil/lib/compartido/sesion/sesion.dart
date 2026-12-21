import 'package:flutter/foundation.dart';

import 'almacen_seguro.dart';

/// Datos mínimos del usuario autenticado que necesita toda la app.
@immutable
class UsuarioSesion {
  const UsuarioSesion({
    required this.id,
    required this.correo,
    required this.rol,
    this.nombre,
    this.telefono,
  });

  final String id;
  final String correo;
  final String? nombre;
  final String? telefono;
  final String rol;

  String get nombreVisible =>
      (nombre != null && nombre!.trim().isNotEmpty) ? nombre!.trim() : correo;

  factory UsuarioSesion.desdeJson(Map<String, dynamic> json) => UsuarioSesion(
    id: json['id'] as String,
    correo: json['correo'] as String,
    nombre: json['nombre'] as String?,
    telefono: json['telefono'] as String?,
    rol: (json['rol'] as String?) ?? 'USER',
  );
}

enum EstadoSesion { iniciando, sinServidor, sinSesion, activa }

/// Estado de sesión compartido. El token de acceso vive solo en memoria;
/// la renovación se guarda cifrada en [AlmacenSeguro].
class Sesion extends ChangeNotifier {
  Sesion(this._almacen);

  final AlmacenSeguro _almacen;

  EstadoSesion _estado = EstadoSesion.iniciando;
  String? _servidor;
  String? _tokenAcceso;
  String? _renovacion;
  UsuarioSesion? _usuario;

  EstadoSesion get estado => _estado;
  String? get servidor => _servidor;
  String? get tokenAcceso => _tokenAcceso;
  String? get renovacion => _renovacion;
  UsuarioSesion? get usuario => _usuario;
  bool get tieneRenovacion => _renovacion != null && _renovacion!.isNotEmpty;

  /// Lee lo guardado en el dispositivo. No contacta al servidor.
  Future<void> cargar() async {
    _servidor = await _almacen.leerServidor();
    _renovacion = await _almacen.leerRenovacion();
    _estado = _servidor == null
        ? EstadoSesion.sinServidor
        : EstadoSesion.sinSesion;
    notifyListeners();
  }

  Future<void> definirServidor(String url) async {
    final limpio = normalizarServidor(url);
    if (limpio != _servidor) {
      await _limpiarCredenciales();
    }
    _servidor = limpio;
    await _almacen.guardarServidor(limpio);
    if (_estado == EstadoSesion.sinServidor ||
        _estado == EstadoSesion.iniciando) {
      _estado = EstadoSesion.sinSesion;
    }
    notifyListeners();
  }

  void iniciar(String tokenAcceso, UsuarioSesion usuario) {
    _tokenAcceso = tokenAcceso;
    _usuario = usuario;
    _estado = EstadoSesion.activa;
    notifyListeners();
  }

  void actualizarAcceso(String tokenAcceso) {
    _tokenAcceso = tokenAcceso;
  }

  void actualizarUsuario(UsuarioSesion usuario) {
    _usuario = usuario;
    notifyListeners();
  }

  Future<void> guardarRenovacion(String? token) async {
    final valor = (token == null || token.isEmpty) ? null : token;
    if (valor == _renovacion) return;
    _renovacion = valor;
    await _almacen.guardarRenovacion(valor);
  }

  /// Cierra la sesión local (también la usa el cliente cuando la renovación falla).
  Future<void> cerrar() async {
    await _limpiarCredenciales();
    _estado = _servidor == null
        ? EstadoSesion.sinServidor
        : EstadoSesion.sinSesion;
    notifyListeners();
  }

  Future<void> _limpiarCredenciales() async {
    _tokenAcceso = null;
    _usuario = null;
    _renovacion = null;
    await _almacen.guardarRenovacion(null);
  }

  /// Quita espacios y la barra final; agrega `http://` si falta el esquema.
  static String normalizarServidor(String url) {
    var limpio = url.trim();
    while (limpio.endsWith('/')) {
      limpio = limpio.substring(0, limpio.length - 1);
    }
    if (!limpio.startsWith('http://') && !limpio.startsWith('https://')) {
      limpio = 'http://$limpio';
    }
    return limpio;
  }
}
