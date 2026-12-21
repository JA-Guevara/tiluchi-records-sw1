import 'package:flutter/foundation.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/sesion/sesion.dart';
import '../datos/acceso_api.dart';

/// Estado de los formularios de acceso. La sesión vive en [Sesion].
class AccesoControlador extends ChangeNotifier {
  AccesoControlador(this._api, this._sesion);

  final AccesoApi _api;
  final Sesion _sesion;

  bool _ocupado = false;
  String? _error;

  bool get ocupado => _ocupado;
  String? get error => _error;

  Future<bool> ingresar(String correo, String contrasena) =>
      _ejecutar(() async {
        final r = await _api.iniciarSesion(correo, contrasena);
        _sesion.iniciar(r.tokenAcceso, r.usuario);
      });

  Future<bool> registrar(String correo, String contrasena, String? nombre) =>
      _ejecutar(() async {
        final r = await _api.registrar(correo, contrasena, nombre: nombre);
        _sesion.iniciar(r.tokenAcceso, r.usuario);
      });

  Future<bool> solicitarRecuperacion(String correo) =>
      _ejecutar(() => _api.solicitarRecuperacion(correo));

  Future<bool> restablecer(String token, String nueva) =>
      _ejecutar(() => _api.restablecer(token, nueva));

  /// Al abrir la app: si hay renovación guardada, entra sin pedir datos.
  Future<void> restaurarSesion() async {
    if (!_sesion.tieneRenovacion || _sesion.servidor == null) return;
    try {
      final r = await _api.restaurar();
      if (r != null) {
        _sesion.iniciar(r.tokenAcceso, r.usuario);
      } else {
        await _sesion.cerrar();
      }
    } on ErrorApi catch (e) {
      // Sin red se conserva la renovación para intentarlo después.
      if (!e.esSinConexion) await _sesion.cerrar();
    }
  }

  Future<void> cerrarSesion() async {
    await _api.cerrarSesion();
    await _sesion.cerrar();
  }

  void limpiarError() {
    if (_error == null) return;
    _error = null;
    notifyListeners();
  }

  Future<bool> _ejecutar(Future<void> Function() accion) async {
    _ocupado = true;
    _error = null;
    notifyListeners();
    try {
      await accion();
      return true;
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      return false;
    } finally {
      _ocupado = false;
      notifyListeners();
    }
  }
}
