import 'dart:io';

import '../../../compartido/red/cliente_api.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/red/transferencia.dart';
import '../dominio/activo.dart';

class SubidaFirmada {
  const SubidaFirmada(this.activoId, this.url, this.tamanoMaximo, this.expira);
  final String activoId;
  final Uri url;
  final int tamanoMaximo;
  final DateTime expira;

  bool get vigente =>
      DateTime.now().isBefore(expira.subtract(const Duration(seconds: 30)));
}

class UrlTemporal {
  const UrlTemporal(this.url, this.nombreArchivo, this.tipoMime);
  final Uri url;
  final String nombreArchivo;
  final String tipoMime;
}

/// Endpoints de `activos_multimedia` (RF-16 a RF-21).
class ArchivosApi {
  ArchivosApi(this._api) : _transferencia = Transferencia(_api.transporte);

  final ClienteApi _api;
  final Transferencia _transferencia;

  Future<List<Activo>> listar(String proyectoId, {String? origen}) async {
    final datos = await _api.get(
      '$prefijoApi/proyectos/$proyectoId/activos',
      consulta: {'origen': origen},
    );
    if (datos is! List) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor devolvió una lista de archivos inválida.',
      );
    }
    return [
      for (final item in datos) Activo.desdeJson(item as Map<String, dynamic>),
    ];
  }

  Future<SubidaFirmada> solicitarSubida(
    String proyectoId, {
    required String nombreArchivo,
    required String tipoMime,
    required int tamano,
    required String tipoActivo,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/activos/subidas',
      cuerpo: {
        'tipo': tipoActivo,
        'nombre_archivo': nombreArchivo,
        'tipo_mime': tipoMime,
        'tamano_estimado_bytes': tamano,
      },
    );
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor no devolvió la dirección de subida.',
      );
    }
    return SubidaFirmada(
      datos['activo_id'] as String,
      _api.urlFirmada(datos['url_subida'] as String),
      datos['tamano_max_bytes'] as int,
      DateTime.now().add(Duration(seconds: datos['expira_segundos'] as int)),
    );
  }

  Future<void> transferir(
    SubidaFirmada subida,
    File archivo,
    String tipoMime, {
    void Function(double)? alAvanzar,
  }) =>
      _transferencia.subir(subida.url, archivo, tipoMime, alAvanzar: alAvanzar);

  /// El backend mide la duración real con FFprobe (RF-20).
  Future<Activo> confirmar(String activoId) async {
    final datos = await _api.post(
      '$prefijoApi/activos/$activoId/confirmar',
      cuerpo: const <String, Object?>{},
    );
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor no confirmó el archivo.',
      );
    }
    return Activo.desdeJson(datos);
  }

  Future<UrlTemporal> vista(String activoId) => _urlTemporal(activoId, 'vista');

  Future<UrlTemporal> descarga(String activoId) =>
      _urlTemporal(activoId, 'descarga');

  Future<File> descargarArchivo(
    String activoId, {
    void Function(double)? alAvanzar,
  }) async {
    final temporal = await descarga(activoId);
    return _transferencia.descargar(
      temporal.url,
      temporal.nombreArchivo,
      alAvanzar: alAvanzar,
    );
  }

  /// Recorta un audio o video y crea un archivo nuevo (RF-20).
  Future<void> recortar(
    String activoId, {
    required double inicio,
    required double fin,
    String? nombre,
  }) => _api.post(
    '$prefijoApi/activos/$activoId/recortar',
    cuerpo: {
      'inicio_segundos': inicio,
      'fin_segundos': fin,
      if (nombre != null && nombre.trim().isNotEmpty)
        'nombre_salida': nombre.trim(),
    },
  );

  Future<void> eliminar(String activoId) =>
      _api.delete('$prefijoApi/activos/$activoId');

  /// Importa audio o vídeo directamente desde un enlace público.
  Future<Activo> importarEnlace(
    String proyectoId, {
    required String url,
    String modo = 'audio',
    String? nombre,
  }) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/activos/importar-enlace',
      cuerpo: {
        'url': url.trim(),
        'modo': modo,
        if (nombre != null && nombre.trim().isNotEmpty)
          'nombre_opcional': nombre.trim(),
      },
    );
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor no devolvió el archivo importado.',
      );
    }
    return Activo.desdeJson(datos);
  }

  /// Carga una canción de muestra (AYU-03) para probar el estudio en 1 clic.
  Future<Activo> cargarMuestra(String proyectoId) async {
    final datos = await _api.post(
      '$prefijoApi/proyectos/$proyectoId/activos/muestra',
      cuerpo: const <String, Object?>{},
    );
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor no devolvió la pista de muestra.',
      );
    }
    return Activo.desdeJson(datos);
  }

  Future<UrlTemporal> _urlTemporal(String activoId, String tipo) async {
    final datos = await _api.get('$prefijoApi/activos/$activoId/$tipo');
    if (datos is! Map<String, dynamic>) {
      throw const ErrorApi(
        TipoErrorApi.respuestaInvalida,
        'El servidor no devolvió la dirección del archivo.',
      );
    }
    return UrlTemporal(
      _api.urlFirmada(datos['url'] as String),
      datos['nombre_archivo'] as String,
      datos['tipo_mime'] as String,
    );
  }
}
