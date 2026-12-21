import '../../../compartido/formato.dart';

/// Archivo multimedia del proyecto (`MediaAsset` del backend).
class Activo {
  const Activo({
    required this.id,
    required this.proyectoId,
    required this.tipo,
    required this.origen,
    required this.estado,
    required this.nombreArchivo,
    required this.tipoMime,
    this.tamanoBytes,
    this.duracionSegundos,
    this.creadoEn,
  });

  final String id;
  final String proyectoId;
  final String tipo;
  final String origen;
  final String estado;
  final String nombreArchivo;
  final String tipoMime;
  final int? tamanoBytes;
  final double? duracionSegundos;
  final DateTime? creadoEn;

  bool get listo => estado == 'READY';
  bool get generado => origen == 'GENERATED';
  bool get esAudio => tipoMime.startsWith('audio/');
  bool get esVideo => tipoMime.startsWith('video/');
  bool get esImagen => tipoMime.startsWith('image/');
  bool get reproducible => listo && (esAudio || esVideo);

  String get tipoLegible => nombresTipo[tipo] ?? tipo;

  factory Activo.desdeJson(Map<String, dynamic> json) => Activo(
    id: json['id'] as String,
    proyectoId: json['proyecto_id'] as String,
    tipo: json['tipo'] as String,
    origen: json['origen'] as String,
    estado: json['estado'] as String,
    nombreArchivo: json['nombre_archivo'] as String,
    tipoMime: json['tipo_mime'] as String,
    tamanoBytes: json['tamano_bytes'] as int?,
    duracionSegundos: (json['duracion_segundos'] as num?)?.toDouble(),
    creadoEn: fechaDesdeJson(json['creado_en']),
  );
}

const Map<String, String> nombresTipo = {
  'PROJECT_COVER_IMAGE': 'Portada',
  'ORIGINAL_AUDIO': 'Audio original',
  'ORIGINAL_VIDEO': 'Video original',
  'INSTRUMENTAL_STEM': 'Pista instrumental',
  'VOCAL_STEM': 'Pista de voz',
  'RECORDED_TAKE': 'Grabación',
  'FINAL_MIX': 'Mezcla final',
  'FACE_SWAP_SOURCE_IMAGE': 'Foto de rostro',
  'FACE_SWAP_SOURCE_VIDEO': 'Video para reemplazo facial',
  'FACE_SWAP_PREVIEW_IMAGE': 'Vista previa facial',
  'FACE_SWAP_RESULT_VIDEO': 'Reemplazo facial',
  'STORYBOARD_SCENE_IMAGE': 'Imagen de escena',
  'VIDEO_CLIP': 'Clip de escena',
  'FINAL_VIDEOCLIP': 'Videoclip',
  'KARAOKE_VIDEO': 'Video de karaoke',
  'KARAOKE_PERFORMANCE_VIDEO': 'Interpretación de karaoke',
};

/// Límite de subida desde el celular (RNF-M07).
const int tamanoMaximoSubida = 250 * 1024 * 1024;

/// Qué quiere subir el usuario. Cada categoría fija el tipo de activo del
/// backend y los MIME que acepta (`activos_multimedia/domain/reglas.py`).
enum CategoriaSubida {
  audio('ORIGINAL_AUDIO', 'Audio'),
  video('ORIGINAL_VIDEO', 'Video'),
  grabacion('RECORDED_TAKE', 'Grabación'),
  fotoRostro('FACE_SWAP_SOURCE_IMAGE', 'Foto de rostro'),
  portada('PROJECT_COVER_IMAGE', 'Portada');

  const CategoriaSubida(this.tipoActivo, this.etiqueta);

  final String tipoActivo;
  final String etiqueta;

  bool aceptaMime(String mime) => switch (this) {
    CategoriaSubida.audio => mimesAudio.contains(mime),
    CategoriaSubida.video => mimesVideo.contains(mime),
    CategoriaSubida.grabacion =>
      mimesAudio.contains(mime) || mimesVideo.contains(mime),
    CategoriaSubida.fotoRostro ||
    CategoriaSubida.portada => mimesImagen.contains(mime),
  };

  /// Categoría por defecto para un archivo elegido sin indicar cuál.
  static CategoriaSubida paraMime(String mime) {
    if (mime.startsWith('video/')) return CategoriaSubida.video;
    if (mime.startsWith('image/')) return CategoriaSubida.fotoRostro;
    return CategoriaSubida.audio;
  }
}

const Set<String> mimesAudio = {
  'audio/mpeg',
  'audio/mp3',
  'audio/wav',
  'audio/x-wav',
  'audio/wave',
  'audio/ogg',
  'audio/webm',
  'audio/mp4',
  'audio/aac',
  'audio/flac',
};

const Set<String> mimesVideo = {
  'video/mp4',
  'video/webm',
  'video/quicktime',
  'video/x-matroska',
  'video/mpeg',
};

const Set<String> mimesImagen = {
  'image/jpeg',
  'image/jpg',
  'image/png',
  'image/webp',
};

/// Valida un archivo antes de subirlo. Devuelve el motivo o `null`.
String? validarArchivoSubida(
  CategoriaSubida categoria,
  String tipoMime,
  int tamano,
) {
  if (!categoria.aceptaMime(tipoMime)) {
    return 'Ese formato no se acepta como ${categoria.etiqueta.toLowerCase()}.';
  }
  if (tamano <= 0) return 'El archivo está vacío.';
  if (tamano > tamanoMaximoSubida) {
    return 'El archivo supera el máximo de 250 MB.';
  }
  return null;
}

/// Motivo por el que el recorte no es válido, o `null`.
String? validarRecorte(double inicio, double fin, double? duracion) {
  if (inicio < 0) return 'El inicio no puede ser negativo.';
  if (fin - inicio < 1) return 'El recorte debe durar al menos 1 segundo.';
  if (duracion != null && fin > duracion + 0.5) {
    return 'El fin supera la duración del archivo.';
  }
  return null;
}
