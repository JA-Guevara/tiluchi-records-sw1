import 'dart:convert';
import 'dart:io';

import 'package:path_provider/path_provider.dart';

/// Entrada almacenada en caché local con fecha de última sincronización (MOV-03).
class EntradaCache {
  const EntradaCache(this.datos, this.guardadoEn);

  final Object? datos;
  final DateTime guardadoEn;
}

abstract interface class AlmacenCacheLocal {
  Future<EntradaCache?> leer(String clave);
  Future<void> guardar(String clave, Object? datos);
  Future<void> borrar(String clave);
}

/// Implementación en disco (JSON en soporte de la app). Falla en silencio en entornos sin disco.
class CacheLocalArchivo implements AlmacenCacheLocal {
  const CacheLocalArchivo();

  Future<File?> _archivo(String clave) async {
    try {
      final dir = await getApplicationSupportDirectory();
      final segura = clave.replaceAll(RegExp(r'[^a-zA-Z0-9_-]'), '_');
      return File('${dir.path}/tiluchi_cache_$segura.json');
    } catch (_) {
      return null;
    }
  }

  @override
  Future<EntradaCache?> leer(String clave) async {
    try {
      final archivo = await _archivo(clave);
      if (archivo == null || !archivo.existsSync()) return null;
      final mapa = jsonDecode(await archivo.readAsString());
      if (mapa is! Map<String, dynamic>) return null;
      final fecha = DateTime.tryParse(mapa['guardado_en'] as String? ?? '');
      if (fecha == null) return null;
      return EntradaCache(mapa['datos'], fecha);
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> guardar(String clave, Object? datos) async {
    try {
      final archivo = await _archivo(clave);
      if (archivo == null) return;
      await archivo.writeAsString(
        jsonEncode({
          'guardado_en': DateTime.now().toIso8601String(),
          'datos': datos,
        }),
      );
    } catch (_) {
      // La caché es un respaldo: nunca bloquea el flujo principal.
    }
  }

  @override
  Future<void> borrar(String clave) async {
    try {
      final archivo = await _archivo(clave);
      if (archivo != null && archivo.existsSync()) {
        await archivo.delete();
      }
    } catch (_) {}
  }
}

/// Implementación en memoria para pruebas unitarias (LSP).
class CacheLocalMemoria implements AlmacenCacheLocal {
  final Map<String, EntradaCache> _datos = {};

  @override
  Future<EntradaCache?> leer(String clave) async => _datos[clave];

  @override
  Future<void> guardar(String clave, Object? datos) async {
    _datos[clave] = EntradaCache(datos, DateTime.now());
  }

  @override
  Future<void> borrar(String clave) async {
    _datos.remove(clave);
  }
}
