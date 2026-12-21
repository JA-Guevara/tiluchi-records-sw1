/// Utilidades puras de formato para la interfaz en español.
library;

String formatoFecha(DateTime? fecha) {
  if (fecha == null) return '—';
  final local = fecha.toLocal();
  String dos(int n) => n.toString().padLeft(2, '0');
  return '${dos(local.day)}/${dos(local.month)}/${local.year} '
      '${dos(local.hour)}:${dos(local.minute)}';
}

String formatoRelativo(DateTime? fecha, {DateTime? ahora}) {
  if (fecha == null) return '—';
  final diferencia = (ahora ?? DateTime.now()).difference(fecha.toLocal());
  if (diferencia.inSeconds < 60) return 'hace un momento';
  if (diferencia.inMinutes < 60) return 'hace ${diferencia.inMinutes} min';
  if (diferencia.inHours < 24) return 'hace ${diferencia.inHours} h';
  if (diferencia.inDays < 7) {
    return diferencia.inDays == 1 ? 'ayer' : 'hace ${diferencia.inDays} días';
  }
  return formatoFecha(fecha);
}

String formatoTamano(int? bytes) {
  if (bytes == null) return '—';
  if (bytes < 1024) return '$bytes B';
  if (bytes < 1024 * 1024) return '${(bytes / 1024).toStringAsFixed(0)} KB';
  if (bytes < 1024 * 1024 * 1024) {
    return '${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB';
  }
  return '${(bytes / (1024 * 1024 * 1024)).toStringAsFixed(2)} GB';
}

String formatoDuracion(num? segundos) {
  if (segundos == null) return '—';
  final total = segundos.round();
  final minutos = total ~/ 60;
  final resto = total % 60;
  return '$minutos:${resto.toString().padLeft(2, '0')}';
}

DateTime? fechaDesdeJson(Object? valor) =>
    valor is String ? DateTime.tryParse(valor) : null;

/// Tipo MIME a partir de la extensión (el picker de Android no siempre lo da).
String tipoMimeDesdeNombre(String nombre) {
  final extension = nombre.contains('.')
      ? nombre.split('.').last.toLowerCase()
      : '';
  return switch (extension) {
    'mp3' => 'audio/mpeg',
    'wav' => 'audio/wav',
    'm4a' => 'audio/mp4',
    'aac' => 'audio/aac',
    'ogg' || 'oga' => 'audio/ogg',
    'flac' => 'audio/flac',
    'webm' => 'video/webm',
    'mp4' => 'video/mp4',
    'mov' => 'video/quicktime',
    'mkv' => 'video/x-matroska',
    '3gp' => 'video/3gpp',
    'jpg' || 'jpeg' => 'image/jpeg',
    'png' => 'image/png',
    'webp' => 'image/webp',
    _ => 'application/octet-stream',
  };
}
