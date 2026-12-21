/// Conversación, contexto y acciones confirmables del asistente (RF-64–68, IA-03/06).
class ResumenConversacion {
  const ResumenConversacion(this.id, this.titulo, this.actualizadoEn);

  final String id;
  final String titulo;
  final DateTime? actualizadoEn;

  factory ResumenConversacion.desdeJson(Map<String, dynamic> json) =>
      ResumenConversacion(
        json['id'] as String,
        (json['titulo'] as String?) ?? 'Conversación',
        DateTime.tryParse((json['actualizado_en'] as String?) ?? ''),
      );
}

class AccionSugerida {
  const AccionSugerida({
    required this.tipo,
    required this.titulo,
    required this.descripcion,
    this.parametros = const {},
  });

  final String tipo;
  final String titulo;
  final String descripcion;
  final Map<String, dynamic> parametros;

  factory AccionSugerida.desdeJson(Map<String, dynamic> json) => AccionSugerida(
    tipo: (json['tipo'] as String?) ?? '',
    titulo: (json['titulo'] as String?) ?? '',
    descripcion: (json['descripcion'] as String?) ?? '',
    parametros: json['parametros'] is Map<String, dynamic>
        ? Map<String, dynamic>.from(json['parametros'] as Map<String, dynamic>)
        : const {},
  );
}

class MensajeChat {
  const MensajeChat({
    required this.deUsuario,
    required this.contenido,
    this.proveedor,
    this.acciones = const [],
  });

  final bool deUsuario;
  final String contenido;
  final String? proveedor;
  final List<AccionSugerida> acciones;

  factory MensajeChat.desdeJson(Map<String, dynamic> json) => MensajeChat(
    deUsuario: json['rol'] == 'user' || json['rol'] == 'usuario',
    contenido: (json['contenido'] as String?) ?? '',
    proveedor: json['proveedor'] as String?,
  );

  MensajeChat conTexto(
    String texto, {
    String? proveedor,
    List<AccionSugerida>? acciones,
  }) => MensajeChat(
    deUsuario: deUsuario,
    contenido: texto,
    proveedor: proveedor ?? this.proveedor,
    acciones: acciones ?? this.acciones,
  );
}

/// Sugerencia de publicación (título, descripción y etiquetas).
class Publicacion {
  const Publicacion(this.titulo, this.descripcion, this.etiquetas);

  final String titulo;
  final String descripcion;
  final List<String> etiquetas;

  factory Publicacion.desdeJson(Map<String, dynamic> json) => Publicacion(
    (json['titulo'] as String?) ?? '',
    (json['descripcion'] as String?) ?? '',
    [for (final e in (json['etiquetas'] as List?) ?? const []) '$e'],
  );

  String get textoCompleto => [
    titulo,
    '',
    descripcion,
    if (etiquetas.isNotEmpty) '',
    if (etiquetas.isNotEmpty)
      etiquetas.map((e) => e.startsWith('#') ? e : '#$e').join(' '),
  ].join('\n');
}

/// Cambio en el flujo de una respuesta del asistente.
sealed class PasoRespuesta {
  const PasoRespuesta();
}

class InicioRespuesta extends PasoRespuesta {
  const InicioRespuesta(this.conversacionId, this.proveedor);
  final String conversacionId;
  final String? proveedor;
}

class FragmentoRespuesta extends PasoRespuesta {
  const FragmentoRespuesta(this.texto);
  final String texto;
}

class AccionesRespuesta extends PasoRespuesta {
  const AccionesRespuesta(this.acciones);
  final List<AccionSugerida> acciones;
}

class FinRespuesta extends PasoRespuesta {
  const FinRespuesta({this.acciones = const []});
  final List<AccionSugerida> acciones;
}

List<AccionSugerida> _leerAcciones(Object? valor) {
  if (valor is! List) return const [];
  return [
    for (final item in valor.whereType<Map<String, dynamic>>())
      if ((item['tipo'] as String? ?? '').isNotEmpty &&
          (item['titulo'] as String? ?? '').isNotEmpty)
        AccionSugerida.desdeJson(item),
  ];
}

/// Traduce un evento SSE del asistente (`inicio`, `token`, `acciones`, `fin`).
PasoRespuesta? pasoDesdeEvento(String evento, Object? datos) {
  final mapa = datos is Map<String, dynamic>
      ? datos
      : const <String, dynamic>{};
  return switch (evento) {
    'inicio' when mapa['conversacion_id'] is String => InicioRespuesta(
      mapa['conversacion_id'] as String,
      mapa['proveedor'] as String?,
    ),
    'token' => FragmentoRespuesta((mapa['texto'] as String?) ?? ''),
    'acciones' => AccionesRespuesta(_leerAcciones(mapa['acciones'])),
    'fin' => FinRespuesta(acciones: _leerAcciones(mapa['acciones'])),
    _ => null,
  };
}

String etiquetaPantallaAsistente(String pantalla) => switch (pantalla) {
  'proyectos' => 'Proyectos',
  'archivos' => 'Archivos del proyecto',
  'karaoke' => 'Karaoke',
  'videoclip' => 'Videoclip',
  'reemplazo_facial' => 'Reemplazo facial',
  'procesos' => 'Procesos',
  'perfil' => 'Perfil',
  'avisos' => 'Avisos',
  _ => 'Estudio',
};

List<String> chipsPorPantallaAsistente(String pantalla) => switch (pantalla) {
  'archivos' => const [
    '¿Qué archivo uso para karaoke?',
    '¿Cómo preparo mi canción?',
  ],
  'karaoke' => const [
    '¿Qué calidad me conviene?',
    '¿Cómo reviso la letra antes del video?',
  ],
  'videoclip' => const [
    'Dame 4 ideas de escenas',
    '¿Qué formato uso para TikTok?',
  ],
  'reemplazo_facial' => const [
    '¿Qué foto da mejor resultado?',
    '¿Para qué es el consentimiento?',
  ],
  'procesos' => const [
    '¿Por qué falló mi proceso?',
    '¿Cómo reviso lo pendiente?',
  ],
  'avisos' => const [
    'Tengo una revisión pendiente, ¿qué hago?',
    '¿Cómo activo los avisos push?',
  ],
  _ => const [
    '¿Qué puedo hacer con TiluchiRecords?',
    'Quiero crear un nuevo proyecto',
  ],
};

bool esProveedorRespaldo(String? proveedor) {
  if (proveedor == null) return false;
  final b = proveedor.toLowerCase();
  return b.contains('respaldo') || b.contains('reglas');
}

String etiquetaProveedorAsistente(String? proveedor) {
  if (proveedor == null || proveedor.isEmpty) return 'Tiluchi';
  if (esProveedorRespaldo(proveedor)) return 'Guía local (sin IA generativa)';
  if (proveedor.toLowerCase().contains('ollama')) return 'IA local (Ollama)';
  if (proveedor.toLowerCase().contains('gemini')) return 'Gemini';
  return proveedor;
}
