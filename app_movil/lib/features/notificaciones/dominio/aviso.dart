import '../../../compartido/formato.dart';

/// Aviso de bandeja (RF-64 / `notifications`): puede pertenecer a un proceso o ser general.
class Aviso {
  const Aviso({
    required this.id,
    this.tipo = 'AVISO',
    this.tituloServidor,
    this.cuerpoServidor,
    this.enlace,
    this.procesoId,
    this.proyectoId,
    this.estado,
    required this.creadaEn,
    this.leidaEn,
  });

  final String id;
  final String tipo;
  final String? tituloServidor;
  final String? cuerpoServidor;
  final String? enlace;
  final String? procesoId;
  final String? proyectoId;
  final String? estado;
  final DateTime creadaEn;
  final DateTime? leidaEn;

  bool get leido => leidaEn != null;
  bool get tieneProceso => procesoId != null && procesoId!.isNotEmpty;

  String get titulo {
    final t = tituloServidor?.trim();
    if (t != null && t.isNotEmpty) return t;
    return switch (estado) {
      'COMPLETED' => 'Proceso completado',
      'FAILED' => 'Un proceso falló',
      'CANCELLED' => 'Proceso cancelado',
      'WAITING_USER' => 'Revisión pendiente',
      _ => 'Aviso',
    };
  }

  String get cuerpo {
    final c = cuerpoServidor?.trim();
    if (c != null && c.isNotEmpty) return c;
    return switch (estado) {
      'COMPLETED' => 'Tu resultado ya está listo. Toca para verlo.',
      'FAILED' => 'Toca para ver el motivo y reintentar.',
      'CANCELLED' => 'El proceso se canceló.',
      'WAITING_USER' => 'Hay algo listo para que lo revises.',
      _ => 'Revisa tu bandeja de notificaciones.',
    };
  }

  Aviso marcadoLeido(DateTime cuando) => Aviso(
    id: id,
    tipo: tipo,
    tituloServidor: tituloServidor,
    cuerpoServidor: cuerpoServidor,
    enlace: enlace,
    procesoId: procesoId,
    proyectoId: proyectoId,
    estado: estado,
    creadaEn: creadaEn,
    leidaEn: leidaEn ?? cuando,
  );

  factory Aviso.desdeJson(Map<String, dynamic> json) => Aviso(
    id: json['id'] as String,
    tipo: (json['tipo'] as String?) ?? 'AVISO',
    tituloServidor: json['titulo'] as String?,
    cuerpoServidor: json['cuerpo'] as String?,
    enlace: json['enlace'] as String?,
    procesoId: json['proceso_id'] as String?,
    proyectoId: json['proyecto_id'] as String?,
    estado: json['estado'] as String?,
    creadaEn: fechaDesdeJson(json['creada_en']) ?? DateTime.now(),
    leidaEn: fechaDesdeJson(json['leida_en']),
  );
}

/// Preferencias de notificaciones del usuario (`GET/PUT /notificaciones/preferencias`).
class PreferenciasAvisos {
  const PreferenciasAvisos({
    required this.pushHabilitado,
    required this.tiposSilenciados,
    this.tiposDisponibles = const [
      'PROCESO_COMPLETADO',
      'PROCESO_FALLIDO',
      'REVISION_PENDIENTE',
      'CONSENTIMIENTO_REVOCADO',
    ],
  });

  final bool pushHabilitado;
  final Set<String> tiposSilenciados;
  final List<String> tiposDisponibles;

  PreferenciasAvisos copiar({
    bool? pushHabilitado,
    Set<String>? tiposSilenciados,
  }) => PreferenciasAvisos(
    pushHabilitado: pushHabilitado ?? this.pushHabilitado,
    tiposSilenciados: tiposSilenciados ?? this.tiposSilenciados,
    tiposDisponibles: tiposDisponibles,
  );

  Map<String, Object?> aJson() => {
    'push_habilitado': pushHabilitado,
    'tipos_silenciados': tiposSilenciados.toList()..sort(),
  };

  factory PreferenciasAvisos.desdeJson(Map<String, dynamic> json) =>
      PreferenciasAvisos(
        pushHabilitado: (json['push_habilitado'] as bool?) ?? true,
        tiposSilenciados: {
          for (final item in (json['tipos_silenciados'] as List? ?? const []))
            '$item',
        },
        tiposDisponibles: [
          for (final item in (json['tipos_disponibles'] as List? ?? const []))
            '$item',
        ],
      );
}

String etiquetaTipoAviso(String tipo) => switch (tipo) {
  'PROCESO_COMPLETADO' => 'Proceso completado',
  'PROCESO_FALLIDO' => 'Proceso fallido',
  'REVISION_PENDIENTE' => 'Revisión pendiente',
  'CONSENTIMIENTO_REVOCADO' => 'Consentimiento revocado',
  _ => tipo,
};

/// Datos mínimos de una notificación push entrante (agnóstico de Firebase).
class AvisoPushEntrante {
  const AvisoPushEntrante({
    required this.id,
    required this.titulo,
    required this.cuerpo,
    this.tipo = 'AVISO',
    this.enlace,
    this.procesoId,
  });

  final String id;
  final String titulo;
  final String cuerpo;
  final String tipo;
  final String? enlace;
  final String? procesoId;

  String? get procesoIdEfectivo => (procesoId != null && procesoId!.isNotEmpty)
      ? procesoId
      : procesoIdDesdeEnlace(enlace);
}

/// Extrae el `proceso_id` de enlaces emitidos por el backend
/// (p. ej. `/proyectos/{pid}/procesos?proceso={id}` o `/procesos/{id}`).
String? procesoIdDesdeEnlace(String? enlace) {
  if (enlace == null || enlace.trim().isEmpty) return null;
  final uri = Uri.tryParse(enlace.trim());
  if (uri == null) return null;
  final porQuery = uri.queryParameters['proceso']?.trim();
  if (porQuery != null && porQuery.isNotEmpty) return porQuery;
  final segmentos = uri.pathSegments;
  final idx = segmentos.indexOf('procesos');
  if (idx != -1 && idx + 1 < segmentos.length) {
    final candidato = segmentos[idx + 1].trim();
    if (candidato.isNotEmpty) return candidato;
  }
  return null;
}

/// Avisos que llegaron desde la consulta anterior y que no se leyeron.
List<Aviso> avisosNuevos(Iterable<Aviso> antes, Iterable<Aviso> ahora) {
  final conocidos = {for (final a in antes) a.id};
  return [
    for (final a in ahora)
      if (!a.leido && !conocidos.contains(a.id)) a,
  ];
}
