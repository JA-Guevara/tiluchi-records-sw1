import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../compartido/red/errores.dart';
import '../datos/asistente_api.dart';
import '../dominio/conversacion.dart';

/// Chat con el asistente creativo con contexto, SSE y acciones confirmables.
class AsistenteControlador extends ChangeNotifier {
  AsistenteControlador(
    this.api,
    this.proyectoId, {
    this.pantalla,
    this.procesoId,
  });

  final AsistenteApi api;
  final String? proyectoId;
  final String? pantalla;
  final String? procesoId;

  List<ResumenConversacion> _conversaciones = const [];
  List<MensajeChat> _mensajes = const [];
  String? _conversacionId;
  String? _ultimoProveedor;
  bool _cargando = false;
  bool _respondiendo = false;
  String? _error;
  StreamSubscription<PasoRespuesta>? _flujo;
  bool _cerrado = false;

  List<ResumenConversacion> get conversaciones => _conversaciones;
  List<MensajeChat> get mensajes => _mensajes;
  String? get conversacionId => _conversacionId;
  String? get ultimoProveedor => _ultimoProveedor;
  bool get cargando => _cargando;
  bool get respondiendo => _respondiendo;
  String? get error => _error;

  Future<void> cargarConversaciones() async {
    try {
      _conversaciones = await api.conversaciones(proyectoId);
      _notificar();
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      _notificar();
    }
  }

  Future<void> abrir(String conversacionId) async {
    await _detener();
    _cargando = true;
    _error = null;
    _conversacionId = conversacionId;
    _mensajes = const [];
    _notificar();
    try {
      _mensajes = await api.mensajes(conversacionId);
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      _cargando = false;
      _notificar();
    }
  }

  Future<void> nueva() async {
    await _detener();
    _conversacionId = null;
    _ultimoProveedor = null;
    _mensajes = const [];
    _error = null;
    _notificar();
  }

  Future<String?> eliminar(String conversacionId) async {
    try {
      await api.eliminar(conversacionId);
      if (_conversacionId == conversacionId) await nueva();
      await cargarConversaciones();
      return 'Conversación eliminada.';
    } on ErrorApi catch (e) {
      return e.mensaje;
    }
  }

  void descartarAccion(int indiceMensaje, int indiceAccion) {
    if (indiceMensaje < 0 || indiceMensaje >= _mensajes.length) return;
    final actual = _mensajes[indiceMensaje];
    final restantes = [
      for (var i = 0; i < actual.acciones.length; i++)
        if (i != indiceAccion) actual.acciones[i],
    ];
    _mensajes = [
      for (var i = 0; i < _mensajes.length; i++)
        i == indiceMensaje
            ? actual.conTexto(actual.contenido, acciones: restantes)
            : _mensajes[i],
    ];
    _notificar();
  }

  Future<ResultadoAccionAsistente> confirmarAccion(
    int indiceMensaje,
    int indiceAccion,
    AccionSugerida accion,
  ) async {
    final res = await api.ejecutarAccion(accion);
    descartarAccion(indiceMensaje, indiceAccion);
    return res;
  }

  /// Devuelve un mensaje de error, o `null` si se envió.
  Future<String?> enviar(String texto) async {
    final mensaje = texto.trim();
    if (mensaje.isEmpty || _respondiendo) return null;
    if (mensaje.length > 4000) {
      return 'El mensaje no puede superar 4000 caracteres.';
    }
    _error = null;
    _respondiendo = true;
    _mensajes = [
      ..._mensajes,
      MensajeChat(deUsuario: true, contenido: mensaje),
      const MensajeChat(deUsuario: false, contenido: ''),
    ];
    _notificar();
    final completado = Completer<String?>();
    final respuesta = StringBuffer();
    String? proveedor;
    var acciones = const <AccionSugerida>[];

    void actualizarUltimo() {
      _mensajes = [
        ..._mensajes.sublist(0, _mensajes.length - 1),
        _mensajes.last.conTexto(
          respuesta.toString(),
          proveedor: proveedor,
          acciones: acciones,
        ),
      ];
      _notificar();
    }

    void terminar(String? error) {
      _respondiendo = false;
      _flujo = null;
      if (error != null) {
        _error = error;
        if (respuesta.isEmpty) {
          _mensajes = _mensajes.sublist(0, _mensajes.length - 1);
        }
      }
      _notificar();
      if (!completado.isCompleted) completado.complete(error);
      unawaited(cargarConversaciones());
    }

    _flujo = api
        .enviar(
          mensaje: mensaje,
          proyectoId: proyectoId,
          conversacionId: _conversacionId,
          pantalla: pantalla,
          procesoId: procesoId,
        )
        .listen(
          (paso) {
            switch (paso) {
              case InicioRespuesta(:final conversacionId, proveedor: final p):
                _conversacionId = conversacionId;
                proveedor = p;
                _ultimoProveedor = p;
              case FragmentoRespuesta(:final texto):
                respuesta.write(texto);
                actualizarUltimo();
              case AccionesRespuesta(acciones: final lista):
                if (lista.isNotEmpty) {
                  acciones = lista;
                  actualizarUltimo();
                }
              case FinRespuesta(acciones: final lista):
                if (acciones.isEmpty && lista.isNotEmpty) {
                  acciones = lista;
                  actualizarUltimo();
                }
            }
          },
          onError: (Object e) => terminar(
            e is ErrorApi
                ? e.mensaje
                : 'Se interrumpió la respuesta del asistente.',
          ),
          onDone: () => terminar(
            respuesta.isEmpty ? 'El asistente no devolvió respuesta.' : null,
          ),
          cancelOnError: true,
        );
    return completado.future;
  }

  Future<void> detener() => _detener();

  Future<void> _detener() async {
    await _flujo?.cancel();
    _flujo = null;
    _respondiendo = false;
    _notificar();
  }

  void _notificar() {
    if (!_cerrado) notifyListeners();
  }

  @override
  void dispose() {
    _cerrado = true;
    _flujo?.cancel();
    super.dispose();
  }
}
