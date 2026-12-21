/// Nombres de rutas y sus argumentos.
///
/// Las features no se importan entre sí (RNF-M10): para abrir la pantalla de
/// otra feature navegan por nombre y `app/rutas.dart` resuelve cuál es.
library;

abstract final class Rutas {
  static const proyecto = '/proyecto';
  static const proceso = '/proceso';
  static const revisionLetra = '/karaoke/revision';
  static const nuevoKaraoke = '/karaoke/nuevo';
  static const reproductor = '/archivos/reproductor';
  static const subirArchivo = '/archivos/subir';
  static const avisos = '/avisos';
  static const servidor = '/servidor';
  static const reemplazoFacial = '/reemplazo-facial';
  static const nuevoVideoclip = '/videoclip/nuevo';
  static const revisionVideoclip = '/videoclip/revision';
  static const asistente = '/asistente';
  static const mezcla = '/karaoke/mezcla';
}

class ArgsProyecto {
  const ArgsProyecto(this.proyectoId, this.titulo);
  final String proyectoId;
  final String titulo;
}

class ArgsProceso {
  const ArgsProceso(this.procesoId);
  final String procesoId;
}

class ArgsRevisionLetra {
  const ArgsRevisionLetra(this.proyectoId, this.procesoId);
  final String proyectoId;
  final String procesoId;
}

/// Opción simple de archivo para elegir en otra feature, sin compartir modelos.
class OpcionArchivo {
  const OpcionArchivo(this.id, this.nombre);
  final String id;
  final String nombre;
}

class ArgsNuevoKaraoke {
  const ArgsNuevoKaraoke(this.proyectoId, this.audios);
  final String proyectoId;
  final List<OpcionArchivo> audios;
}

class ArgsReproductor {
  const ArgsReproductor(this.activoId, this.nombre, this.tipoMime);
  final String activoId;
  final String nombre;
  final String tipoMime;
}

class ArgsSubirArchivo {
  const ArgsSubirArchivo(this.proyectoId, {this.categoriaSugerida});
  final String proyectoId;

  /// `audio`, `video`, `grabacion`, `fotoRostro` o `portada`.
  final String? categoriaSugerida;
}

/// Pantallas que solo necesitan el proyecto (reemplazo facial, videoclip, asistente).
class ArgsDelProyecto {
  const ArgsDelProyecto(this.proyectoId);
  final String proyectoId;
}

class ArgsRevisionVideoclip {
  const ArgsRevisionVideoclip(this.proyectoId, this.procesoId);
  final String proyectoId;
  final String procesoId;
}
