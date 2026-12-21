import '../../../compartido/formato.dart';

enum EstadoProceso {
  pendiente('PENDING', 'En cola'),
  procesando('PROCESSING', 'Procesando'),
  esperandoUsuario('WAITING_USER', 'Espera tu revisión'),
  completado('COMPLETED', 'Completado'),
  fallido('FAILED', 'Falló'),
  cancelado('CANCELLED', 'Cancelado'),
  desconocido('', 'Desconocido');

  const EstadoProceso(this.valor, this.etiqueta);

  final String valor;
  final String etiqueta;

  bool get terminal =>
      this == completado || this == fallido || this == cancelado;
  bool get activo => this == pendiente || this == procesando;

  static EstadoProceso desde(Object? valor) => EstadoProceso.values.firstWhere(
    (e) => e.valor == valor,
    orElse: () => EstadoProceso.desconocido,
  );
}

const Map<String, String> nombresTipoProceso = {
  'AUDIO_SEPARATION': 'Separación de voz e instrumental',
  'GENERATE_FINAL_MIX': 'Mezcla final',
  'GENERATE_KARAOKE': 'Karaoke',
  'ANALYZE_VIDEO_FACES': 'Análisis de rostros',
  'FACE_SWAP_PREVIEW': 'Vista previa facial',
  'FACE_SWAP': 'Reemplazo facial',
  'ANALYZE_AUDIO': 'Análisis de audio',
  'GENERATE_STORYBOARD': 'Guion del videoclip',
  'GENERATE_VIDEO_CLIPS': 'Escenas del videoclip',
  'COMPOSE_VIDEOCLIP': 'Montaje del videoclip',
  'PRODUCE_VIDEOCLIP': 'Videoclip',
};

String nombreTipoProceso(String tipo) => nombresTipoProceso[tipo] ?? tipo;

class Etapa {
  const Etapa({
    required this.nombre,
    required this.orden,
    required this.estado,
    required this.progreso,
    this.mensaje,
  });

  final String nombre;
  final int orden;
  final EstadoProceso estado;
  final int progreso;
  final String? mensaje;

  factory Etapa.desdeJson(Map<String, dynamic> json) => Etapa(
    nombre: json['nombre'] as String,
    orden: json['orden'] as int,
    estado: EstadoProceso.desde(json['estado']),
    progreso: (json['progreso'] as int?) ?? 0,
    mensaje: json['mensaje'] as String?,
  );
}

class Proceso {
  const Proceso({
    required this.id,
    required this.proyectoId,
    required this.tipo,
    required this.estado,
    required this.progreso,
    this.etapaActual,
    this.posicionCola,
    this.tiempoEstimadoSegundos,
    this.mensajeError,
    this.resultado,
    this.etapas = const [],
    this.creadoEn,
  });

  final String id;
  final String proyectoId;
  final String tipo;
  final EstadoProceso estado;
  final int progreso;
  final String? etapaActual;
  final int? posicionCola;
  final int? tiempoEstimadoSegundos;
  final String? mensajeError;
  final Map<String, dynamic>? resultado;
  final List<Etapa> etapas;
  final DateTime? creadoEn;

  String get nombre => nombreTipoProceso(tipo);
  bool get esKaraoke => tipo == 'GENERATE_KARAOKE';
  bool get puedeCancelar =>
      estado.activo || estado == EstadoProceso.esperandoUsuario;
  bool get puedeReintentar =>
      estado == EstadoProceso.fallido || estado == EstadoProceso.cancelado;
  bool get esperaRevisionLetra =>
      esKaraoke && estado == EstadoProceso.esperandoUsuario;
  bool get esVideoclip => tipo == 'PRODUCE_VIDEOCLIP';
  bool get esperaRevisionVideoclip =>
      esVideoclip && estado == EstadoProceso.esperandoUsuario;

  factory Proceso.desdeJson(Map<String, dynamic> json) => Proceso(
    id: json['id'] as String,
    proyectoId: json['proyecto_id'] as String,
    tipo: json['tipo'] as String,
    estado: EstadoProceso.desde(json['estado']),
    progreso: (json['progreso'] as int?) ?? 0,
    etapaActual: json['etapa_actual'] as String?,
    posicionCola: json['posicion_cola'] as int?,
    tiempoEstimadoSegundos: json['tiempo_estimado_segundos'] as int?,
    mensajeError: json['mensaje_error'] as String?,
    resultado: json['resultado'] as Map<String, dynamic>?,
    etapas: _etapas(json['etapas']),
    creadoEn: fechaDesdeJson(json['creado_en']),
  );

  /// Aplica una instantánea SSE (`progreso` o `fin`) sobre el detalle actual.
  Proceso conInstantanea(Map<String, dynamic> carga) => Proceso(
    id: id,
    proyectoId: proyectoId,
    tipo: tipo,
    estado: EstadoProceso.desde(carga['estado']),
    progreso: (carga['progreso'] as int?) ?? progreso,
    etapaActual: carga['etapa_actual'] as String?,
    posicionCola: carga['posicion_cola'] as int?,
    tiempoEstimadoSegundos: carga['tiempo_estimado_segundos'] as int?,
    mensajeError: carga['mensaje_error'] as String?,
    resultado: carga['resultado'] as Map<String, dynamic>?,
    etapas: carga.containsKey('etapas') ? _etapas(carga['etapas']) : etapas,
    creadoEn: creadoEn,
  );

  static List<Etapa> _etapas(Object? valor) {
    if (valor is! List) return const [];
    final etapas = [
      for (final e in valor)
        if (e is Map<String, dynamic>) Etapa.desdeJson(e),
    ]..sort((a, b) => a.orden.compareTo(b.orden));
    return etapas;
  }
}

class EstadoCola {
  const EstadoCola(
    this.pendientes,
    this.gpuOcupada,
    this.iaDisponible,
    this.detalle,
  );
  final int pendientes;
  final bool gpuOcupada;
  final bool iaDisponible;
  final String detalle;

  factory EstadoCola.desdeJson(Map<String, dynamic> json) => EstadoCola(
    json['pendientes'] as int,
    json['gpu_ocupada'] as bool,
    json['ia_disponible'] as bool,
    json['detalle'] as String,
  );
}
