import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../dominio/segmento.dart';

/// Endpoints de `estudio_karaoke` (RF-24 a RF-35) que usa la app.
class KaraokeApi {
  KaraokeApi(this._api);

  final ClienteApi _api;

  /// Lanza el karaoke y devuelve el id del proceso creado.
  Future<String> crear(
    String proyectoId, {
    required String audioActivoId,
    String calidad = 'alta',
    String? idioma,
    bool pausarRevisionLetra = true,
    double volumenVozGuia = 0,
    Map<String, Object?>? estilo,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/karaoke',
      cuerpo: {
        'audio_activo_id': audioActivoId,
        'calidad_separacion': calidad,
        'idioma': ?idioma,
        'pausar_revision_letra': pausarRevisionLetra,
        'volumen_voz_guia': volumenVozGuia,
        'estilo': ?estilo,
      },
    );
    return _procesoId(datos);
  }

  /// Solo separa voz e instrumental.
  /// Pistas listas para mezclar: instrumentales y tomas de voz.
  Future<({List<OpcionArchivo> instrumentales, List<OpcionArchivo> tomas})>
  pistasParaMezcla(String proyectoId) async {
    final datos = await _api.get('$prefijoApi/proyectos/$proyectoId/activos');
    if (datos is! List) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor devolvió una lista de archivos inválida.',
      );
    }
    final listos = [
      for (final a in datos.whereType<Map<String, dynamic>>())
        if (a['estado'] == 'READY') a,
    ];
    List<OpcionArchivo> de(String tipo) => [
      for (final a in listos)
        if (a['tipo'] == tipo)
          OpcionArchivo(a['id'] as String, a['nombre_archivo'] as String),
    ];
    return (
      instrumentales: de('INSTRUMENTAL_STEM'),
      tomas: de('RECORDED_TAKE'),
    );
  }

  /// Mezcla una toma de voz con la pista (RF-33). Devuelve el proceso.
  Future<String> mezclar(
    String proyectoId, {
    required String instrumentalId,
    required String tomaId,
    double volumenVoz = 1,
    double volumenPista = 0.85,
    int desfaseMs = 0,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/karaoke/mezcla',
      cuerpo: {
        'instrumental_activo_id': instrumentalId,
        'toma_activo_id': tomaId,
        'volumen_voz': volumenVoz,
        'volumen_pista': volumenPista,
        'desfase_ms': desfaseMs,
      },
    );
    return _procesoId(datos);
  }

  Future<String> separar(
    String proyectoId, {
    required String audioActivoId,
    String calidad = 'alta',
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/karaoke/separar',
      cuerpo: {'audio_activo_id': audioActivoId, 'calidad_separacion': calidad},
    );
    return _procesoId(datos);
  }

  /// Segmentos transcritos que esperan revisión.
  Future<List<Segmento>> segmentos(String procesoId) async {
    final datos = await _api.get('$prefijoApi/procesos/$procesoId');
    if (datos is! Map<String, dynamic>) throw _invalida();
    final intermedio = datos['estado_intermedio'];
    final lista = intermedio is Map<String, dynamic>
        ? intermedio['segmentos']
        : null;
    if (lista is! List) return const [];
    return [
      for (final s in lista)
        if (s is Map<String, dynamic>) Segmento.desdeJson(s),
    ];
  }

  /// Guarda la letra; con [aprobar] el proceso continúa con el render.
  Future<String> revisarLetra(
    String proyectoId,
    String procesoId,
    List<Map<String, Object?>> segmentos, {
    required bool aprobar,
  }) async {
    final datos = await _api.patch(
      '$prefijoApi/proyectos/$proyectoId/karaoke/$procesoId/letra',
      cuerpo: {'segmentos': segmentos, 'aprobar_y_continuar': aprobar},
    );
    if (datos is Map<String, dynamic> && datos['mensaje'] is String) {
      return datos['mensaje'] as String;
    }
    return aprobar ? 'Letra aprobada.' : 'Letra guardada.';
  }

  static String _procesoId(Object? datos) {
    if (datos is Map<String, dynamic> && datos['proceso_id'] is String) {
      return datos['proceso_id'] as String;
    }
    throw _invalida();
  }

  static ErrorApi _invalida() => const ErrorApi(
    TipoErrorApi.respuestaInvalida,
    'El servidor devolvió una respuesta de karaoke inválida.',
  );
}
