import 'dart:async';
import 'dart:convert';

/// Un evento Server-Sent Events: `event: <nombre>` + `data: <json>`.
class EventoSse {
  const EventoSse(this.evento, this.datos);

  final String evento;
  final Object? datos;
}

/// Convierte un bloque `event: x\ndata: {...}` en un evento.
/// Devuelve `null` para comentarios o bloques sin datos.
EventoSse? analizarBloqueSse(String bloque) {
  var evento = 'message';
  final lineasDatos = <String>[];
  for (final linea in const LineSplitter().convert(bloque)) {
    if (linea.isEmpty || linea.startsWith(':')) continue;
    final separador = linea.indexOf(':');
    final campo = separador < 0 ? linea : linea.substring(0, separador);
    var valor = separador < 0 ? '' : linea.substring(separador + 1);
    if (valor.startsWith(' ')) valor = valor.substring(1);
    if (campo == 'event') evento = valor;
    if (campo == 'data') lineasDatos.add(valor);
  }
  if (lineasDatos.isEmpty) return null;
  final texto = lineasDatos.join('\n');
  try {
    return EventoSse(evento, jsonDecode(texto));
  } on FormatException {
    return EventoSse(evento, texto);
  }
}

/// Transforma un flujo de bytes HTTP en eventos SSE.
Stream<EventoSse> eventosSse(Stream<List<int>> bytes) async* {
  var pendiente = '';
  await for (final trozo in bytes.transform(utf8.decoder)) {
    pendiente += trozo.replaceAll('\r\n', '\n');
    var fin = pendiente.indexOf('\n\n');
    while (fin >= 0) {
      final bloque = pendiente.substring(0, fin);
      pendiente = pendiente.substring(fin + 2);
      final evento = analizarBloqueSse(bloque);
      if (evento != null) yield evento;
      fin = pendiente.indexOf('\n\n');
    }
  }
  final ultimo = analizarBloqueSse(pendiente);
  if (ultimo != null) yield ultimo;
}
