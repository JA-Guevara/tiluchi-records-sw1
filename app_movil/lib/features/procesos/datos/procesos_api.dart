import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/red/sse.dart';
import '../dominio/proceso.dart';

/// Endpoints de `orquestacion_procesos` (RF-57 a RF-63).
class ProcesosApi {
  ProcesosApi(this._api);

  final ClienteApi _api;

  Future<List<Proceso>> listarDeProyecto(String proyectoId) async {
    final datos = await _api.get('$prefijoApi/proyectos/$proyectoId/procesos');
    if (datos is! List) throw _invalida();
    return [
      for (final item in datos) Proceso.desdeJson(item as Map<String, dynamic>),
    ];
  }

  Future<Proceso> detalle(String procesoId) async {
    final datos = await _api.get('$prefijoApi/procesos/$procesoId');
    if (datos is! Map<String, dynamic>) throw _invalida();
    return Proceso.desdeJson(datos);
  }

  Future<EstadoCola> estadoCola() async {
    final datos = await _api.get('$prefijoApi/cola/estado');
    if (datos is! Map<String, dynamic>) throw _invalida();
    return EstadoCola.desdeJson(datos);
  }

  Future<String> cancelar(String procesoId) => _control(procesoId, 'cancelar');

  Future<String> reintentar(String procesoId) =>
      _control(procesoId, 'reintentar');

  /// Eventos `progreso` y `fin` del avance en vivo (RF-62).
  Stream<EventoSse> eventos(String procesoId) async* {
    final respuesta = await _api.abrirFlujo(
      '$prefijoApi/procesos/$procesoId/eventos',
      consulta: {'max_iteraciones': 1200},
    );
    yield* eventosSse(respuesta.stream);
  }

  Future<String> _control(String procesoId, String accion) async {
    final datos = await _api.post('$prefijoApi/procesos/$procesoId/$accion');
    if (datos is Map<String, dynamic> && datos['mensaje'] is String) {
      return datos['mensaje'] as String;
    }
    return 'Listo.';
  }

  static ErrorApi _invalida() => const ErrorApi(
    TipoErrorApi.respuestaInvalida,
    'El servidor devolvió un proceso inválido.',
  );
}
