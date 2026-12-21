/// Segmento de letra con tiempos (`estado_intermedio.segmentos` del karaoke).
class Segmento {
  const Segmento({
    required this.inicio,
    required this.fin,
    required this.texto,
    this.traduccion,
    this.palabras = const [],
  });

  final double inicio;
  final double fin;
  final String texto;
  final String? traduccion;
  final List<Map<String, dynamic>> palabras;

  factory Segmento.desdeJson(Map<String, dynamic> json) {
    final inicio = ((json['inicio'] ?? json['start'] ?? 0) as num).toDouble();
    final fin = ((json['fin'] ?? json['end'] ?? inicio + 1) as num).toDouble();
    final palabras = json['palabras'] ?? json['words'];
    return Segmento(
      inicio: inicio,
      fin: fin,
      texto: ((json['texto'] ?? json['text'] ?? '') as String).trim(),
      traduccion: json['traduccion'] as String?,
      palabras: palabras is List
          ? [
              for (final p in palabras)
                if (p is Map<String, dynamic>) p,
            ]
          : const [],
    );
  }
}

/// Arma los segmentos editados para `PATCH .../letra`.
///
/// Conserva los tiempos. Si el texto de un segmento cambió, descarta los tiempos
/// por palabra (ya no corresponden) y el backend los reparte de nuevo.
/// Los segmentos que quedan vacíos se omiten.
List<Map<String, Object?>> segmentosEditados(
  List<Segmento> originales,
  List<String> textos,
) {
  assert(originales.length == textos.length);
  final salida = <Map<String, Object?>>[];
  for (var i = 0; i < originales.length; i++) {
    final original = originales[i];
    final texto = textos[i].trim();
    if (texto.isEmpty) continue;
    final cambio = texto != original.texto;
    salida.add({
      'inicio': original.inicio,
      'fin': original.fin,
      'texto': texto,
      'traduccion': original.traduccion,
      'palabras': cambio
          ? const <Map<String, Object?>>[]
          : [
              for (final p in original.palabras)
                {
                  'texto': p['texto'] ?? p['word'],
                  'inicio': p['inicio'] ?? p['start'],
                  'fin': p['fin'] ?? p['end'],
                },
            ],
    });
  }
  return salida;
}

String tiempoSegmento(double segundos) {
  final total = segundos.floor();
  final decimas = ((segundos - total) * 10).floor();
  return '${total ~/ 60}:${(total % 60).toString().padLeft(2, '0')}.$decimas';
}
