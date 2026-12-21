import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/red/sse.dart';
import '../dominio/conversacion.dart';

class ResultadoAccionAsistente {
  const ResultadoAccionAsistente({
    required this.mensaje,
    this.proyectoCreadoId,
    this.proyectoCreadoTitulo,
    this.procesoAbrirId,
    this.rutaWeb,
  });

  final String mensaje;
  final String? proyectoCreadoId;
  final String? proyectoCreadoTitulo;
  final String? procesoAbrirId;
  final String? rutaWeb;
}

/// Endpoints de `asistente_creativo` + ejecución confirmada de acciones (IA-06).
class AsistenteApi {
  AsistenteApi(this._api);

  final ClienteApi _api;

  Future<List<ResumenConversacion>> conversaciones(String? proyectoId) async {
    if (proyectoId == null) return const [];
    final datos = await _api.get(
      '$prefijoApi/proyectos/$proyectoId/asistente/conversaciones',
    );
    if (datos is! List) throw _invalida();
    return [
      for (final c in datos.whereType<Map<String, dynamic>>())
        ResumenConversacion.desdeJson(c),
    ];
  }

  Future<List<MensajeChat>> mensajes(String conversacionId) async {
    final datos = await _api.get(
      '$prefijoApi/asistente/conversaciones/$conversacionId',
    );
    if (datos is! Map<String, dynamic> || datos['mensajes'] is! List) {
      throw _invalida();
    }
    return [
      for (final m
          in (datos['mensajes'] as List).whereType<Map<String, dynamic>>())
        MensajeChat.desdeJson(m),
    ];
  }

  Future<void> eliminar(String conversacionId) =>
      _api.delete('$prefijoApi/asistente/conversaciones/$conversacionId');

  /// Envía un mensaje con contexto de pantalla y entrega la respuesta en vivo.
  Stream<PasoRespuesta> enviar({
    required String mensaje,
    String? proyectoId,
    String? conversacionId,
    String? pantalla,
    String? procesoId,
  }) async* {
    final tieneContexto =
        pantalla != null || proyectoId != null || procesoId != null;
    final respuesta = await _api.abrirFlujo(
      '$prefijoApi/asistente/mensajes',
      metodo: 'POST',
      cuerpo: {
        'mensaje': mensaje,
        'proyecto_id': ?proyectoId,
        'conversacion_id': ?conversacionId,
        'stream': true,
        if (tieneContexto)
          'contexto': {
            'pantalla': ?pantalla,
            'proyecto_id': ?proyectoId,
            'proceso_id': ?procesoId,
          },
      },
    );
    await for (final e in eventosSse(respuesta.stream)) {
      final paso = pasoDesdeEvento(e.evento, e.datos);
      if (paso != null) yield paso;
      if (paso is FinRespuesta) return;
    }
  }

  /// IA-06 / RNF-SEG-02: ejecuta una acción sugerida tras confirmación del usuario.
  Future<ResultadoAccionAsistente> ejecutarAccion(AccionSugerida accion) async {
    final p = accion.parametros;
    switch (accion.tipo) {
      case 'abrir_pantalla':
        return ResultadoAccionAsistente(
          mensaje: 'Abriendo sección sugerida.',
          rutaWeb: p['ruta'] as String?,
        );
      case 'crear_proyecto':
        final datos = await _api.post(
          '$prefijoApi/proyectos',
          cuerpo: {
            'titulo': (p['titulo'] as String?) ?? 'Nueva producción Tiluchi',
            if (p['descripcion'] is String) 'descripcion': p['descripcion'],
          },
        );
        if (datos is! Map<String, dynamic>) throw _invalida();
        final id = datos['id'] as String?;
        final titulo = (datos['titulo'] as String?) ?? 'Proyecto';
        return ResultadoAccionAsistente(
          mensaje: 'Proyecto "$titulo" creado.',
          proyectoCreadoId: id,
          proyectoCreadoTitulo: titulo,
        );
      case 'separar_audio':
        final proyId = (p['proyecto_id'] as String?) ?? '';
        final audioId = (p['audio_activo_id'] as String?) ?? '';
        final calidad = p['calidad_separacion'] == 'rapida' ? 'rapida' : 'alta';
        final datos = await _api.post(
          '$prefijoApi/proyectos/$proyId/karaoke/separar',
          cuerpo: {'audio_activo_id': audioId, 'calidad_separacion': calidad},
        );
        final procId = datos is Map<String, dynamic>
            ? datos['proceso_id'] as String?
            : null;
        return ResultadoAccionAsistente(
          mensaje: 'Separación encolada.',
          procesoAbrirId: procId,
        );
      case 'reintentar_proceso':
        final procId = (p['proceso_id'] as String?) ?? '';
        await _api.post('$prefijoApi/procesos/$procId/reintentar');
        return ResultadoAccionAsistente(
          mensaje: 'Proceso reencolado.',
          procesoAbrirId: procId,
        );
      default:
        throw const ErrorApi(
          TipoErrorApi.datosInvalidos,
          'Esta acción se realiza directamente desde su pantalla.',
        );
    }
  }

  Future<Publicacion> publicacion(
    String proyectoId, {
    required String plataforma,
    String? genero,
    String? notas,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/asistente/publicacion',
      cuerpo: {
        'plataforma': plataforma,
        if (genero != null && genero.trim().isNotEmpty)
          'genero_musical': genero.trim(),
        if (notas != null && notas.trim().isNotEmpty) 'notas': notas.trim(),
      },
    );
    if (datos is! Map<String, dynamic>) throw _invalida();
    return Publicacion.desdeJson(datos);
  }

  static ErrorApi _invalida() => const ErrorApi(
    TipoErrorApi.respuestaInvalida,
    'El servidor devolvió una respuesta del asistente inválida.',
  );
}
