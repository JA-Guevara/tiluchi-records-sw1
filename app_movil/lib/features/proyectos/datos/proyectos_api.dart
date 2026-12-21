import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../dominio/proyecto.dart';

/// Endpoints de `proyectos_estudio` (RF-11 a RF-15).
class ProyectosApi {
  ProyectosApi(this._api);

  final ClienteApi _api;

  Future<PaginaProyectos> listar({
    String? busqueda,
    int pagina = 1,
    int tamano = 20,
  }) async {
    final datos = await _api.get(
      '$prefijoApi/proyectos',
      consulta: {
        'q': (busqueda == null || busqueda.trim().isEmpty)
            ? null
            : busqueda.trim(),
        'ordenar_por': 'actualizado_desc',
        'pagina': pagina,
        'tamano': tamano,
      },
    );
    if (datos is! Map<String, dynamic>) throw _invalida();
    return PaginaProyectos.desdeJson(datos);
  }

  Future<Proyecto> crear(String titulo, {String? descripcion}) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos',
      cuerpo: {
        'titulo': titulo.trim(),
        if (descripcion != null && descripcion.trim().isNotEmpty)
          'descripcion': descripcion.trim(),
      },
    );
    if (datos is! Map<String, dynamic>) throw _invalida();
    return Proyecto.desdeJson(datos);
  }

  Future<void> eliminar(String id) => _api.delete('$prefijoApi/proyectos/$id');

  Future<Proyecto> obtener(String id) async {
    final datos = await _api.get('$prefijoApi/proyectos/$id');
    if (datos is! Map<String, dynamic>) throw _invalida();
    return Proyecto.desdeJson(datos);
  }

  /// Edita título y descripción, o cambia la portada (RF-13).
  Future<Proyecto> actualizar(
    String id, {
    String? titulo,
    String? descripcion,
    String? portadaActivoId,
  }) async {
    final datos = await _api.patch(
      '$prefijoApi/proyectos/$id',
      cuerpo: {
        if (titulo != null) 'titulo': titulo.trim(),
        if (descripcion != null) 'descripcion': descripcion.trim(),
        'portada_activo_id': ?portadaActivoId,
      },
    );
    if (datos is! Map<String, dynamic>) throw _invalida();
    return Proyecto.desdeJson(datos);
  }

  Future<Proyecto> duplicar(String id, String nuevoTitulo) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$id/duplicar',
      cuerpo: {'nuevo_titulo': nuevoTitulo.trim()},
    );
    if (datos is! Map<String, dynamic>) throw _invalida();
    return Proyecto.desdeJson(datos);
  }

  Future<ResumenPanel> resumen() async {
    final datos = await _api.get('$prefijoApi/panel/resumen');
    if (datos is! Map<String, dynamic>) throw _invalida();
    return ResumenPanel.desdeJson(datos);
  }

  Future<Uri> urlVista(String activoId) async {
    final datos = await _api.get('$prefijoApi/activos/$activoId/vista');
    if (datos is Map<String, dynamic> && datos['url'] is String) {
      return _api.urlFirmada(datos['url'] as String);
    }
    throw _invalida();
  }

  static ErrorApi _invalida() => const ErrorApi(
    TipoErrorApi.respuestaInvalida,
    'El servidor devolvió una lista de proyectos inválida.',
  );
}
