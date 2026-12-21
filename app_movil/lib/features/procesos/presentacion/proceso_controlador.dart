import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../compartido/red/errores.dart';
import '../datos/procesos_api.dart';
import '../dominio/proceso.dart';

/// MRF-13: detalle de un proceso con avance en vivo por SSE.
///
/// El servidor cierra el flujo tras unos minutos o al terminar; si el proceso
/// sigue activo se vuelve a conectar, con espera creciente si falla la red.
class ProcesoControlador extends ChangeNotifier {
  ProcesoControlador(this._api, this.procesoId);

  final ProcesosApi _api;
  final String procesoId;

  Proceso? _proceso;
  String? _error;
  bool _enVivo = false;
  bool _ocupado = false;
  bool _cerrado = false;
  StreamSubscription<Object?>? _suscripcion;
  Timer? _reconexion;
  int _fallos = 0;

  Proceso? get proceso => _proceso;
  String? get error => _error;
  bool get enVivo => _enVivo;
  bool get ocupado => _ocupado;

  Future<void> iniciar() async {
    await recargar();
    _seguir();
  }

  Future<void> recargar() async {
    try {
      _proceso = await _api.detalle(procesoId);
      _error = null;
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    }
    _notificar();
  }

  void _seguir() {
    final actual = _proceso;
    if (_cerrado || actual == null || !actual.estado.activo) return;
    _suscripcion?.cancel();
    _enVivo = true;
    _notificar();
    _suscripcion = _api
        .eventos(procesoId)
        .listen(
          (evento) {
            _fallos = 0;
            final datos = evento.datos;
            if (datos is Map<String, dynamic> && _proceso != null) {
              _proceso = _proceso!.conInstantanea(datos);
              _notificar();
            }
          },
          onError: (Object _) => _alCortarse(conError: true),
          onDone: () => _alCortarse(conError: false),
          cancelOnError: true,
        );
  }

  Future<void> _alCortarse({required bool conError}) async {
    _enVivo = false;
    _notificar();
    if (_cerrado) return;
    await recargar();
    if (_proceso?.estado.activo != true) return;
    if (conError) _fallos++;
    final espera = Duration(seconds: conError ? (2 << _fallos.clamp(0, 4)) : 1);
    _reconexion?.cancel();
    _reconexion = Timer(espera, _seguir);
  }

  Future<String?> cancelar() => _control(() => _api.cancelar(procesoId));

  Future<String?> reintentar() async {
    final mensaje = await _control(() => _api.reintentar(procesoId));
    _seguir();
    return mensaje;
  }

  Future<String?> _control(Future<String> Function() accion) async {
    _ocupado = true;
    _notificar();
    try {
      final mensaje = await accion();
      await recargar();
      return mensaje;
    } on ErrorApi catch (e) {
      return e.mensaje;
    } finally {
      _ocupado = false;
      _notificar();
    }
  }

  void _notificar() {
    if (!_cerrado) notifyListeners();
  }

  @override
  void dispose() {
    _cerrado = true;
    _reconexion?.cancel();
    _suscripcion?.cancel();
    super.dispose();
  }
}
