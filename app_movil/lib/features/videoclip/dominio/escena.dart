/// Escena del guion del videoclip (`estado_intermedio.escenas`).
class Escena {
  const Escena({
    required this.titulo,
    required this.promptVisual,
    required this.inicio,
    required this.fin,
    this.descripcion = '',
    this.movimiento = 'zoom',
    this.imagenPropiaActivoId,
    this.imagenGeneradaActivoId,
    this.semilla,
  });

  final String titulo;
  final String descripcion;
  final String promptVisual;
  final double inicio;
  final double fin;
  final String movimiento;
  final String? imagenPropiaActivoId;
  final String? imagenGeneradaActivoId;
  final int? semilla;

  factory Escena.desdeJson(Map<String, dynamic> json) => Escena(
    titulo: (json['titulo'] as String?) ?? '',
    descripcion: (json['descripcion'] as String?) ?? '',
    promptVisual: (json['prompt_visual'] as String?) ?? '',
    inicio: ((json['inicio_segundos'] as num?) ?? 0).toDouble(),
    fin: ((json['fin_segundos'] as num?) ?? 0).toDouble(),
    movimiento: movimientoValido(json['movimiento']),
    imagenPropiaActivoId: json['imagen_propia_activo_id'] as String?,
    imagenGeneradaActivoId: json['imagen_generada_activo_id'] as String?,
    semilla: (json['semilla'] as num?)?.toInt(),
  );

  Map<String, Object?> aJson() => {
    'titulo': titulo,
    'descripcion': descripcion,
    'prompt_visual': promptVisual,
    'inicio_segundos': inicio,
    'fin_segundos': fin,
    'movimiento': movimiento,
    'imagen_propia_activo_id': imagenPropiaActivoId,
    'imagen_generada_activo_id': imagenGeneradaActivoId,
    'semilla': semilla,
  };

  Escena copiar({
    String? titulo,
    String? descripcion,
    String? promptVisual,
    double? inicio,
    double? fin,
    String? movimiento,
  }) => Escena(
    titulo: titulo ?? this.titulo,
    descripcion: descripcion ?? this.descripcion,
    promptVisual: promptVisual ?? this.promptVisual,
    inicio: inicio ?? this.inicio,
    fin: fin ?? this.fin,
    movimiento: movimiento ?? this.movimiento,
    imagenPropiaActivoId: imagenPropiaActivoId,
    imagenGeneradaActivoId: imagenGeneradaActivoId,
    semilla: semilla,
  );
}

const List<String> movimientos = ['zoom', 'paneo', 'svd'];

const Map<String, String> nombresMovimiento = {
  'zoom': 'Zoom',
  'paneo': 'Paneo',
  'svd': 'Animación IA',
};

const List<String> estilosVisuales = [
  'cinematografico',
  'acuarela',
  'animado',
  'cyberpunk',
  'minimalista',
  'neon',
  'vintage',
];

const List<String> formatosVideo = ['16:9', '9:16', '1:1'];

String movimientoValido(Object? valor) =>
    movimientos.contains(valor) ? valor! as String : 'zoom';

enum EtapaRevision { guion, imagenes }

/// Qué revisión espera el proceso PRODUCE_VIDEOCLIP en `WAITING_USER`.
EtapaRevision etapaRevision(
  Map<String, dynamic> intermedio,
  List<Escena> escenas,
) {
  if (intermedio['etapa_revision'] == 'imagenes') return EtapaRevision.imagenes;
  if (intermedio['guion_aprobado'] == true &&
      escenas.any((e) => e.imagenGeneradaActivoId != null)) {
    return EtapaRevision.imagenes;
  }
  return EtapaRevision.guion;
}

/// Motivo por el que el guion no es válido, o `null`.
String? validarEscenas(List<Escena> escenas) {
  if (escenas.isEmpty) return 'El guion necesita al menos una escena.';
  for (var i = 0; i < escenas.length; i++) {
    final e = escenas[i];
    if (e.titulo.trim().isEmpty) return 'La escena ${i + 1} no tiene título.';
    if (e.promptVisual.trim().length < 3) {
      return 'Describe mejor la imagen de la escena ${i + 1}.';
    }
    if (e.fin <= e.inicio) {
      return 'En la escena ${i + 1} el fin debe ser mayor que el inicio.';
    }
  }
  return null;
}

/// Reparte ideas del asistente a lo largo de la canción.
List<Escena>? distribuirEscenas(List<Escena> ideas, double? duracion) {
  if (duracion == null || duracion <= 0 || ideas.isEmpty) return null;
  final n = ideas.length;
  return [
    for (var i = 0; i < n; i++)
      ideas[i].copiar(inicio: duracion * i / n, fin: duracion * (i + 1) / n),
  ];
}
