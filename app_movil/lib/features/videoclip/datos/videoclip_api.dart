import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../dominio/escena.dart';

class AudioDisponible {
  const AudioDisponible(this.id, this.nombre, this.duracion);
  final String id;
  final String nombre;
  final double? duracion;
}

class KaraokeTerminado {
  const KaraokeTerminado(this.procesoId, this.creadoEn);
  final String procesoId;
  final DateTime? creadoEn;
}

class DetalleVideoclip {
  const DetalleVideoclip(this.estado, this.intermedio, this.escenas);
  final String estado;
  final Map<String, dynamic> intermedio;
  final List<Escena> escenas;
}

/// Endpoints de `produccion_videoclip` (RF-46 a RF-56).
class VideoclipApi {
  VideoclipApi(this._api);

  final ClienteApi _api;

  Future<List<AudioDisponible>> audios(String proyectoId) async {
    final datos = await _api.get('$prefijoApi/proyectos/$proyectoId/activos');
    if (datos is! List) throw _invalida();
    return [
      for (final a in datos.whereType<Map<String, dynamic>>())
        if (a['estado'] == 'READY' &&
            ((a['tipo_mime'] as String?) ?? '').startsWith('audio/'))
          AudioDisponible(
            a['id'] as String,
            a['nombre_archivo'] as String,
            (a['duracion_segundos'] as num?)?.toDouble(),
          ),
    ];
  }

  /// Karaokes completados, para usar sus subtítulos en el videoclip.
  Future<List<KaraokeTerminado>> karaokes(String proyectoId) async {
    final datos = await _api.get(
      '$prefijoApi/proyectos/$proyectoId/procesos',
      consulta: {'estado': 'COMPLETED'},
    );
    if (datos is! List) throw _invalida();
    return [
      for (final p in datos.whereType<Map<String, dynamic>>())
        if (p['tipo'] == 'GENERATE_KARAOKE')
          KaraokeTerminado(
            p['id'] as String,
            DateTime.tryParse((p['creado_en'] as String?) ?? ''),
          ),
    ];
  }

  /// Ideas de escenas del asistente creativo (RF-67).
  Future<List<Escena>> ideas(
    String proyectoId, {
    required String tematica,
    required String estilo,
    int cantidad = 4,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/asistente/ideas-guion',
      cuerpo: {
        'tematica': tematica,
        'estilo_visual': estilo,
        'cantidad_escenas': cantidad,
      },
    );
    if (datos is! Map<String, dynamic> || datos['escenas'] is! List) {
      throw _invalida();
    }
    return [
      for (final e
          in (datos['escenas'] as List).whereType<Map<String, dynamic>>())
        Escena.desdeJson(e),
    ];
  }

  Future<String> planificar(
    String proyectoId, {
    required String audioActivoId,
    required String idea,
    required String estilo,
    required String formato,
    required String movimiento,
    required bool revisarGuion,
    required bool revisarImagenes,
    String? karaokeProcesoId,
    List<Escena>? escenasIniciales,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/videoclip',
      cuerpo: {
        'audio_activo_id': audioActivoId,
        'prompt_idea': idea,
        'estilo_visual': estilo,
        'formato': formato,
        'movimiento_defecto': movimiento,
        'pausar_revision_guion': revisarGuion,
        'pausar_revision_imagenes': revisarImagenes,
        'incluir_subtitulos': karaokeProcesoId != null,
        'karaoke_proceso_id': ?karaokeProcesoId,
        if (escenasIniciales != null)
          'escenas_iniciales': [
            for (final e in escenasIniciales)
              {
                'titulo': e.titulo,
                'descripcion': e.descripcion,
                'prompt_visual': e.promptVisual,
                'inicio_segundos': e.inicio,
                'fin_segundos': e.fin,
                'movimiento': e.movimiento,
              },
          ],
      },
    );
    if (datos is Map<String, dynamic> && datos['proceso_id'] is String) {
      return datos['proceso_id'] as String;
    }
    throw _invalida();
  }

  Future<DetalleVideoclip> detalle(String procesoId) async {
    final datos = await _api.get('$prefijoApi/procesos/$procesoId');
    if (datos is! Map<String, dynamic>) throw _invalida();
    final intermedio =
        (datos['estado_intermedio'] as Map<String, dynamic>?) ?? const {};
    final lista = intermedio['escenas'];
    return DetalleVideoclip(
      datos['estado'] as String,
      intermedio,
      lista is List
          ? [
              for (final e in lista.whereType<Map<String, dynamic>>())
                Escena.desdeJson(e),
            ]
          : const [],
    );
  }

  Future<String> revisarGuion(
    String proyectoId,
    String procesoId,
    List<Escena> escenas, {
    required bool aprobar,
  }) async {
    final datos = await _api.patch(
      '$prefijoApi/proyectos/$proyectoId/videoclip/$procesoId/guion',
      cuerpo: {
        'escenas': [for (final e in escenas) e.aJson()],
        'aprobar_y_continuar': aprobar,
      },
    );
    return _mensaje(datos, aprobar ? 'Guion aprobado.' : 'Guion guardado.');
  }

  Future<String> regenerarEscena(
    String proyectoId,
    String procesoId,
    int indice, {
    String? prompt,
    int? semilla,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/videoclip/$procesoId/escenas/$indice/regenerar',
      cuerpo: {'prompt_visual': ?prompt, 'semilla': ?semilla},
    );
    return _mensaje(datos, 'Imagen regenerada.');
  }

  /// Aprueba las imágenes y continúa con la animación y el montaje.
  Future<String> aprobarImagenes(String procesoId) async {
    final datos = await _api.post(
      '$prefijoApi/procesos/$procesoId/aprobar',
      cuerpo: const {'datos': <String, Object?>{}},
    );
    return _mensaje(datos, 'Imágenes aprobadas.');
  }

  Future<Uri> urlVista(String activoId) async {
    final datos = await _api.get('$prefijoApi/activos/$activoId/vista');
    if (datos is Map<String, dynamic> && datos['url'] is String) {
      return _api.urlFirmada(datos['url'] as String);
    }
    throw _invalida();
  }

  static String _mensaje(Object? datos, String porDefecto) =>
      datos is Map<String, dynamic> && datos['mensaje'] is String
      ? datos['mensaje'] as String
      : porDefecto;

  static ErrorApi _invalida() => const ErrorApi(
    TipoErrorApi.respuestaInvalida,
    'El servidor devolvió una respuesta de videoclip inválida.',
  );
}
