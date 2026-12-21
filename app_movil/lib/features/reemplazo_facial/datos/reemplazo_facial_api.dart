import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../dominio/reemplazo.dart';

/// Endpoints de `reemplazo_facial` (RF-36 a RF-45).
class ReemplazoFacialApi {
  ReemplazoFacialApi(this._api);

  final ClienteApi _api;

  Future<String> textoOficial() async {
    final datos = await _api.get('$prefijoApi/consentimientos/texto-oficial');
    if (datos is Map<String, dynamic> && datos['texto_oficial'] is String) {
      return datos['texto_oficial'] as String;
    }
    throw _invalida();
  }

  Future<List<Consentimiento>> consentimientos(String proyectoId) async {
    final datos = await _api.get(
      '$prefijoApi/proyectos/$proyectoId/consentimientos',
    );
    if (datos is! List) throw _invalida();
    return [
      for (final c in datos)
        Consentimiento.desdeJson(c as Map<String, dynamic>),
    ];
  }

  Future<Consentimiento> registrarConsentimiento(
    String proyectoId,
    String texto,
  ) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/consentimientos',
      cuerpo: {'aceptado': true, 'texto_consentimiento': texto},
    );
    if (datos is! Map<String, dynamic>) throw _invalida();
    return Consentimiento.desdeJson(datos);
  }

  /// Revoca y purga fotos, miniaturas y resultados asociados (RF-44).
  Future<String> revocar(String proyectoId, String consentimientoId) async {
    final datos = await _api.delete(
      '$prefijoApi/proyectos/$proyectoId/consentimientos/$consentimientoId',
    );
    if (datos is Map<String, dynamic> && datos['mensaje'] is String) {
      return datos['mensaje'] as String;
    }
    return 'Consentimiento revocado.';
  }

  /// Videos y fotos listos del proyecto, para elegir.
  Future<({List<OpcionArchivo> videos, List<OpcionArchivo> fotos})> material(
    String proyectoId,
  ) async {
    final datos = await _api.get('$prefijoApi/proyectos/$proyectoId/activos');
    if (datos is! List) throw _invalida();
    final videos = <OpcionArchivo>[];
    final fotos = <OpcionArchivo>[];
    for (final a in datos.whereType<Map<String, dynamic>>()) {
      if (a['estado'] != 'READY') continue;
      final mime = (a['tipo_mime'] as String?) ?? '';
      final opcion = OpcionArchivo(
        a['id'] as String,
        a['nombre_archivo'] as String,
      );
      if (mime.startsWith('video/')) videos.add(opcion);
      if (a['tipo'] == 'FACE_SWAP_SOURCE_IMAGE' ||
          a['tipo'] == 'PROJECT_COVER_IMAGE') {
        fotos.add(opcion);
      }
    }
    return (videos: videos, fotos: fotos);
  }

  /// Último análisis completado de cada video del proyecto.
  Future<Map<String, AnalisisRostros>> analisisCompletados(
    String proyectoId,
  ) async {
    final datos = await _api.get(
      '$prefijoApi/proyectos/$proyectoId/procesos',
      consulta: {'estado': 'COMPLETED'},
    );
    if (datos is! List) throw _invalida();
    final procesos =
        datos
            .whereType<Map<String, dynamic>>()
            .where((p) => p['tipo'] == 'ANALYZE_VIDEO_FACES')
            .toList()
          ..sort(
            (a, b) => ((a['creado_en'] as String?) ?? '').compareTo(
              (b['creado_en'] as String?) ?? '',
            ),
          );
    final salida = <String, AnalisisRostros>{};
    for (final p in procesos) {
      final analisis = AnalisisRostros.desdeResultado(
        p['resultado'] as Map<String, dynamic>?,
      );
      if (analisis != null) salida[analisis.videoActivoId] = analisis;
    }
    return salida;
  }

  Future<String> analizar(String proyectoId, String videoActivoId) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/rostros/analisis',
      cuerpo: {'video_activo_id': videoActivoId},
    );
    return _procesoId(datos);
  }

  /// Estado y resultado de un proceso (para seguir el análisis).
  Future<({String estado, Map<String, dynamic>? resultado, String? error})>
  estadoProceso(String procesoId) async {
    final datos = await _api.get('$prefijoApi/procesos/$procesoId');
    if (datos is! Map<String, dynamic>) throw _invalida();
    return (
      estado: datos['estado'] as String,
      resultado: datos['resultado'] as Map<String, dynamic>?,
      error: datos['mensaje_error'] as String?,
    );
  }

  Future<String> vistaPrevia({
    required String proyectoId,
    required String videoActivoId,
    required String consentimientoId,
    required ParReemplazo par,
    required String calidad,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/reemplazo-facial/vista-previa',
      cuerpo: {
        'video_activo_id': videoActivoId,
        'consentimiento_id': consentimientoId,
        'calidad': calidad,
        ...par.aJson(),
      },
    );
    return _procesoId(datos);
  }

  Future<String> reemplazar({
    required String proyectoId,
    required String videoActivoId,
    required String consentimientoId,
    required List<ParReemplazo> pares,
    required String calidad,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/reemplazo-facial',
      cuerpo: cuerpoReemplazo(
        videoActivoId: videoActivoId,
        consentimientoId: consentimientoId,
        pares: pares,
        calidad: calidad,
      ),
    );
    return _procesoId(datos);
  }

  Future<Uri> urlVista(String activoId) async {
    final datos = await _api.get('$prefijoApi/activos/$activoId/vista');
    if (datos is Map<String, dynamic> && datos['url'] is String) {
      return _api.urlFirmada(datos['url'] as String);
    }
    throw _invalida();
  }

  static String _procesoId(Object? datos) {
    if (datos is Map<String, dynamic> && datos['proceso_id'] is String) {
      return datos['proceso_id'] as String;
    }
    throw _invalida();
  }

  static ErrorApi _invalida() => const ErrorApi(
    TipoErrorApi.respuestaInvalida,
    'El servidor devolvió una respuesta de reemplazo facial inválida.',
  );
}
