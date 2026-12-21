import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// RNF-M10: reglas de arquitectura y dependencias (equivalente a backend y web).
///
/// 1. Cada feature declara las 3 capas Clean Architecture: `datos/`, `dominio/`, `presentacion/`.
/// 2. Una feature no importa a otra (navegan por nombre con `compartido/rutas.dart`).
/// 3. `compartido/` no importa features ni `app/`.
/// 4. `dominio/` es Dart puro: sin Flutter, HTTP ni plugins.
/// 5. `datos/` nunca depende de `presentacion/` ni de `package:flutter/material.dart`.
/// 6. `presentacion/` no usa `ClienteApi` ni `package:http` directamente: pasa por `datos/`.
/// 7. Ninguna feature usa `package:http`: todo pasa por `compartido/red/`.
void main() {
  final archivos = Directory('lib')
      .listSync(recursive: true)
      .whereType<File>()
      .where((f) => f.path.endsWith('.dart'))
      .toList();

  String ruta(File f) => f.path.replaceAll(r'\', '/');

  Iterable<String> importaciones(File f) => RegExp(
    r'''^import\s+'([^']+)';''',
    multiLine: true,
  ).allMatches(f.readAsStringSync()).map((m) => m.group(1)!);

  String? featureDe(String camino) =>
      RegExp(r'lib/features/([^/]+)/').firstMatch(camino)?.group(1);

  /// Resuelve una importación relativa a una ruta `lib/...`.
  String resolver(String desde, String importacion) {
    if (importacion.startsWith('package:tiluchi_movil/')) {
      return 'lib/${importacion.substring('package:tiluchi_movil/'.length)}';
    }
    if (importacion.startsWith('package:') || importacion.startsWith('dart:')) {
      return importacion;
    }
    final partes = desde.split('/')..removeLast();
    for (final segmento in importacion.split('/')) {
      if (segmento == '..') {
        partes.removeLast();
      } else if (segmento != '.') {
        partes.add(segmento);
      }
    }
    return partes.join('/');
  }

  test('hay código que revisar', () {
    expect(archivos, isNotEmpty);
  });

  test(
    'cada feature tiene estructura Clean (datos, dominio y presentacion)',
    () {
      final faltantes = <String>[];
      final features = Directory(
        'lib/features',
      ).listSync().whereType<Directory>().toList();
      for (final dir in features) {
        final nombre = ruta(File(dir.path)).split('/').last;
        for (final capa in const ['datos', 'dominio', 'presentacion']) {
          if (!Directory('${dir.path}/$capa').existsSync()) {
            faltantes.add('lib/features/$nombre/$capa');
          }
        }
      }
      expect(faltantes, isEmpty, reason: faltantes.join('\n'));
    },
  );

  test('una feature no importa a otra feature', () {
    final violaciones = <String>[];
    for (final f in archivos) {
      final origen = featureDe(ruta(f));
      if (origen == null) continue;
      for (final i in importaciones(f)) {
        final destino = featureDe(resolver(ruta(f), i));
        if (destino != null && destino != origen) {
          violaciones.add('${ruta(f)} → $i');
        }
      }
    }
    expect(violaciones, isEmpty, reason: violaciones.join('\n'));
  });

  test('compartido no importa features ni app', () {
    final violaciones = <String>[];
    for (final f in archivos.where(
      (f) => ruta(f).startsWith('lib/compartido/'),
    )) {
      for (final i in importaciones(f)) {
        final destino = resolver(ruta(f), i);
        if (destino.startsWith('lib/features/') ||
            destino.startsWith('lib/app/')) {
          violaciones.add('${ruta(f)} → $i');
        }
      }
    }
    expect(violaciones, isEmpty, reason: violaciones.join('\n'));
  });

  test('dominio es Dart puro', () {
    final violaciones = <String>[];
    for (final f in archivos.where((f) => ruta(f).contains('/dominio/'))) {
      for (final i in importaciones(f)) {
        final destino = resolver(ruta(f), i);
        final permitido =
            i.startsWith('dart:') ||
            destino.startsWith('lib/compartido/formato.dart') ||
            (destino.startsWith('lib/features/') &&
                destino.contains('/dominio/'));
        if (!permitido) violaciones.add('${ruta(f)} → $i');
      }
    }
    expect(violaciones, isEmpty, reason: violaciones.join('\n'));
  });

  test('datos no depende de presentacion ni de Flutter Material', () {
    final violaciones = <String>[];
    for (final f in archivos.where((f) => ruta(f).contains('/datos/'))) {
      for (final i in importaciones(f)) {
        final destino = resolver(ruta(f), i);
        if (destino.contains('/presentacion/') ||
            i == 'package:flutter/material.dart' ||
            i == 'package:flutter/widgets.dart') {
          violaciones.add('${ruta(f)} → $i');
        }
      }
    }
    expect(violaciones, isEmpty, reason: violaciones.join('\n'));
  });

  test('presentacion no importa ClienteApi directamente', () {
    final violaciones = <String>[];
    for (final f in archivos.where((f) => ruta(f).contains('/presentacion/'))) {
      for (final i in importaciones(f)) {
        final destino = resolver(ruta(f), i);
        if (destino == 'lib/compartido/red/cliente_api.dart') {
          violaciones.add('${ruta(f)} → $i');
        }
      }
    }
    expect(violaciones, isEmpty, reason: violaciones.join('\n'));
  });

  test('las features no usan package:http', () {
    final violaciones = <String>[];
    for (final f in archivos.where(
      (f) => ruta(f).startsWith('lib/features/'),
    )) {
      if (importaciones(f).any((i) => i.startsWith('package:http/'))) {
        violaciones.add(ruta(f));
      }
    }
    expect(violaciones, isEmpty, reason: violaciones.join('\n'));
  });
}
