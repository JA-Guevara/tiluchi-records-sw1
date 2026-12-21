import '../../../compartido/formato.dart';

class Consentimiento {
  const Consentimiento({
    required this.id,
    required this.vigente,
    required this.texto,
    this.creadoEn,
    this.revocadoEn,
  });

  final String id;
  final bool vigente;
  final String texto;
  final DateTime? creadoEn;
  final DateTime? revocadoEn;

  factory Consentimiento.desdeJson(Map<String, dynamic> json) => Consentimiento(
    id: json['id'] as String,
    vigente: (json['vigente'] as bool?) ?? false,
    texto: (json['texto_consentimiento'] as String?) ?? '',
    creadoEn: fechaDesdeJson(json['creado_en']),
    revocadoEn: fechaDesdeJson(json['revocado_en']),
  );
}

/// Rostro detectado por el análisis (`resultado.rostros` de ANALYZE_VIDEO_FACES).
class Rostro {
  const Rostro({
    required this.indice,
    required this.frameReferencia,
    required this.posicionRostro,
    this.segundo,
    this.apariciones,
    this.miniaturaActivoId,
  });

  final int indice;
  final int frameReferencia;
  final int posicionRostro;
  final double? segundo;
  final int? apariciones;
  final String? miniaturaActivoId;

  factory Rostro.desdeJson(Map<String, dynamic> json) => Rostro(
    indice: (json['id'] as num?)?.toInt() ?? 0,
    frameReferencia: (json['frame_referencia'] as num?)?.toInt() ?? 0,
    posicionRostro: (json['posicion_rostro'] as num?)?.toInt() ?? 0,
    segundo: (json['segundo'] as num?)?.toDouble(),
    apariciones: (json['apariciones'] as num?)?.toInt(),
    miniaturaActivoId: json['miniatura_activo_id'] as String?,
  );
}

/// Resultado de un análisis completado para un video.
class AnalisisRostros {
  const AnalisisRostros(this.videoActivoId, this.rostros);

  final String videoActivoId;
  final List<Rostro> rostros;

  static AnalisisRostros? desdeResultado(Map<String, dynamic>? resultado) {
    if (resultado == null) return null;
    final video = resultado['video_activo_id'];
    final lista = resultado['rostros'];
    if (video is! String || lista is! List) return null;
    return AnalisisRostros(video, [
      for (final r in lista)
        if (r is Map<String, dynamic>) Rostro.desdeJson(r),
    ]);
  }
}

/// Un rostro del video y la foto que lo reemplaza.
class ParReemplazo {
  const ParReemplazo(
    this.fotoActivoId,
    this.frameReferencia,
    this.posicionRostro,
  );

  final String fotoActivoId;
  final int frameReferencia;
  final int posicionRostro;

  Map<String, Object?> aJson() => {
    'foto_activo_id': fotoActivoId,
    'frame_referencia': frameReferencia,
    'posicion_rostro': posicionRostro,
  };
}

/// Motivo por el que todavía no se puede lanzar, o `null` si está listo.
String? validarReemplazo({
  required String? consentimientoId,
  required String? videoActivoId,
  required List<ParReemplazo> pares,
}) {
  if (consentimientoId == null) return 'Registra primero el consentimiento.';
  if (videoActivoId == null) return 'Elige el video de destino.';
  if (pares.isEmpty) {
    return 'Elige al menos un rostro y la foto que lo reemplaza.';
  }
  return null;
}

/// Cuerpo de `POST .../reemplazo-facial`. Con un solo rostro usa los campos
/// simples; con varios, `pares` (reemplazo multi-rostro).
Map<String, Object?> cuerpoReemplazo({
  required String videoActivoId,
  required String consentimientoId,
  required List<ParReemplazo> pares,
  required String calidad,
}) {
  final primero = pares.first;
  return {
    'video_activo_id': videoActivoId,
    'consentimiento_id': consentimientoId,
    'calidad': calidad,
    'foto_activo_id': primero.fotoActivoId,
    'frame_referencia': primero.frameReferencia,
    'posicion_rostro': primero.posicionRostro,
    if (pares.length > 1) 'pares': [for (final p in pares) p.aJson()],
  };
}
