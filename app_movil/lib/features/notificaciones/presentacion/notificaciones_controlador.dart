import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../compartido/red/errores.dart';
import '../datos/avisos_locales.dart';
import '../datos/notificaciones_api.dart';
import '../datos/push_fcm.dart';
import '../dominio/aviso.dart';

/// MRF-14/15/16 y NRF-07: bandeja, contador, preferencias y push FCM Android.
class NotificacionesControlador extends ChangeNotifier {
  NotificacionesControlador(
    this._api,
    this._locales, {
    ServicioPushFcm? push,
    this.intervalo = const Duration(seconds: 20),
  }) : _push = push ?? ServicioPushNulo();

  final NotificacionesApi _api;
  final AvisosLocales _locales;
  final ServicioPushFcm _push;
  final Duration intervalo;

  List<Aviso> _avisos = const [];
  PreferenciasAvisos? _preferencias;
  bool _cargando = false;
  bool _primeraCarga = true;
  String? _error;
  String? _tokenRegistrado;
  final Set<String> _mostradosPorPush = {};
  Timer? _temporizador;

  List<Aviso> get avisos => _avisos;
  PreferenciasAvisos? get preferencias => _preferencias;
  int get noLeidos => _avisos.where((a) => !a.leido).length;
  bool get cargando => _cargando;
  String? get error => _error;
  bool get pushDisponible => _push.disponible;
  bool get pushRegistrado => _tokenRegistrado != null;

  /// Empieza a consultar la bandeja mientras la app está abierta.
  void iniciarConsulta() {
    _temporizador?.cancel();
    cargar();
    _temporizador = Timer.periodic(intervalo, (_) => cargar(silencioso: true));
  }

  void detenerConsulta() {
    _temporizador?.cancel();
    _temporizador = null;
  }

  /// Registra el token FCM del dispositivo si Firebase está disponible y hay permiso.
  Future<bool> registrarPushSiProcede({bool forzar = false}) async {
    if (!_push.disponible) return false;
    final permitido = forzar || await _locales.permisoConcedido();
    if (!permitido) return false;
    final token = await _push.obtenerToken();
    if (token == null || token.isEmpty) return false;
    if (!forzar && token == _tokenRegistrado) return true;
    try {
      await _api.registrarDispositivoFcm(token, nombre: 'Celular Android');
      _tokenRegistrado = token;
      notifyListeners();
      return true;
    } on ErrorApi catch (e) {
      debugPrint('No se pudo registrar dispositivo FCM: ${e.mensaje}');
      return false;
    }
  }

  Future<void> actualizarTokenPush(String token) async {
    if (token.trim().isEmpty) return;
    try {
      await _api.registrarDispositivoFcm(
        token.trim(),
        nombre: 'Celular Android',
      );
      _tokenRegistrado = token.trim();
      notifyListeners();
    } on ErrorApi catch (e) {
      debugPrint('No se pudo renovar dispositivo FCM: ${e.mensaje}');
    }
  }

  /// Da de baja el dispositivo FCM antes de revocar el token de sesión. Nunca lanza.
  Future<void> darDeBajaPush() async {
    final token =
        _tokenRegistrado ??
        (_push.disponible ? await _push.obtenerToken() : null);
    _tokenRegistrado = null;
    if (token == null || token.isEmpty) return;
    try {
      await _api.darDeBajaDispositivo(token);
    } catch (error) {
      debugPrint('No se pudo dar de baja dispositivo FCM: $error');
    }
  }

  /// Muestra el push FCM llegado con la app abierta y refresca la bandeja sin duplicar.
  Future<void> alRecibirPushPrimerPlano(AvisoPushEntrante push) async {
    _mostradosPorPush.add(push.id);
    await _locales.mostrarPush(push);
    await cargar(silencioso: true);
  }

  Future<void> cargar({bool silencioso = false}) async {
    if (!silencioso) {
      _cargando = true;
      _error = null;
      notifyListeners();
    }
    try {
      final ahora = await _api.listar();
      if (!_primeraCarga) {
        for (final aviso in avisosNuevos(_avisos, ahora)) {
          if (_mostradosPorPush.remove(aviso.id)) continue;
          await _locales.mostrar(aviso);
        }
      }
      _primeraCarga = false;
      _avisos = ahora;
      _error = null;
    } on ErrorApi catch (e) {
      if (!silencioso) _error = e.mensaje;
    } finally {
      _cargando = false;
      notifyListeners();
    }
  }

  Future<void> cargarPreferencias() async {
    try {
      _preferencias = await _api.obtenerPreferencias();
      notifyListeners();
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      notifyListeners();
    }
  }

  Future<void> guardarPreferencias(PreferenciasAvisos nuevas) async {
    try {
      _preferencias = await _api.guardarPreferencias(nuevas);
      _error = null;
      notifyListeners();
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      notifyListeners();
    }
  }

  Future<bool> enviarPrueba() async {
    try {
      await _api.enviarPrueba();
      await cargar(silencioso: true);
      return true;
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      notifyListeners();
      return false;
    }
  }

  Future<void> marcarLeido(Aviso aviso) async {
    if (aviso.leido) return;
    try {
      await _api.marcarLeido(aviso.id);
      final ahora = DateTime.now();
      _avisos = [
        for (final a in _avisos) a.id == aviso.id ? a.marcadoLeido(ahora) : a,
      ];
      notifyListeners();
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      notifyListeners();
    }
  }

  Future<void> marcarTodos() async {
    if (noLeidos == 0) return;
    try {
      await _api.marcarTodasLeidas();
      final ahora = DateTime.now();
      _avisos = [for (final a in _avisos) a.marcadoLeido(ahora)];
      _error = null;
      notifyListeners();
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      notifyListeners();
    }
  }

  /// Pide permiso (Android 13+) y registra el dispositivo FCM si está disponible.
  Future<bool> activarAvisos() async {
    final permisoLocal = await _locales.pedirPermiso();
    final permisoFcm = _push.disponible ? await _push.pedirPermiso() : false;
    final concedido = permisoLocal || permisoFcm;
    if (concedido) {
      await registrarPushSiProcede(forzar: true);
    }
    return concedido;
  }

  Future<bool> avisosActivos() => _locales.permisoConcedido();

  void reiniciar() {
    detenerConsulta();
    _avisos = const [];
    _preferencias = null;
    _primeraCarga = true;
    _tokenRegistrado = null;
    _mostradosPorPush.clear();
    notifyListeners();
  }

  @override
  void dispose() {
    _temporizador?.cancel();
    super.dispose();
  }
}
