import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:tiluchi_movil/compartido/formato.dart';
import 'package:tiluchi_movil/compartido/red/sse.dart';
import 'package:tiluchi_movil/features/archivos/dominio/activo.dart';
import 'package:tiluchi_movil/features/asistente/dominio/conversacion.dart';
import 'package:tiluchi_movil/features/karaoke/dominio/segmento.dart';
import 'package:tiluchi_movil/features/notificaciones/dominio/aviso.dart';
import 'package:tiluchi_movil/features/perfil/dominio/perfil_reglas.dart';
import 'package:tiluchi_movil/features/procesos/dominio/proceso.dart';

void main() {
  group('SSE', () {
    test('analiza un bloque con evento y JSON', () {
      final e = analizarBloqueSse('event: progreso\ndata: {"progreso": 40}');
      expect(e!.evento, 'progreso');
      expect(e.datos, {'progreso': 40});
    });

    test('ignora comentarios y bloques sin datos', () {
      expect(analizarBloqueSse(': ping'), isNull);
    });

    test('arma eventos aunque lleguen partidos', () async {
      final trozos = [
        'event: progreso\nda',
        'ta: {"progreso": 10}\n\nevent: fin\r\ndata: {"estado": "COMPLETED"}\r\n\r\n',
      ];
      final eventos = await eventosSse(
        Stream.fromIterable(trozos.map(utf8.encode)),
      ).toList();
      expect(eventos.map((e) => e.evento), ['progreso', 'fin']);
      expect((eventos.last.datos! as Map)['estado'], 'COMPLETED');
    });
  });

  group('Proceso', () {
    final base = Proceso.desdeJson({
      'id': 'p1',
      'proyecto_id': 'x',
      'tipo': 'GENERATE_KARAOKE',
      'estado': 'PROCESSING',
      'progreso': 10,
      'etapas': [
        {'nombre': 'B', 'orden': 2, 'estado': 'PENDING', 'progreso': 0},
        {'nombre': 'A', 'orden': 1, 'estado': 'PROCESSING', 'progreso': 50},
      ],
    });

    test('ordena las etapas', () {
      expect(base.etapas.map((e) => e.nombre), ['A', 'B']);
    });

    test('aplica la instantánea SSE', () {
      final p = base.conInstantanea({'estado': 'WAITING_USER', 'progreso': 60});
      expect(p.estado, EstadoProceso.esperandoUsuario);
      expect(p.esperaRevisionLetra, isTrue);
      expect(p.etapas, hasLength(2));
      expect(p.puedeCancelar, isTrue);
    });

    test('estado desconocido no rompe', () {
      expect(EstadoProceso.desde('NUEVO'), EstadoProceso.desconocido);
    });
  });

  group('Segmentos de letra', () {
    final originales = [
      Segmento.desdeJson({
        'inicio': 1.0,
        'fin': 2.5,
        'texto': 'hola mundo',
        'palabras': [
          {'texto': 'hola', 'inicio': 1.0, 'fin': 1.5},
          {'texto': 'mundo', 'inicio': 1.6, 'fin': 2.5},
        ],
      }),
      Segmento.desdeJson({'start': 3, 'end': 4, 'text': 'chau'}),
    ];

    test('conserva tiempos por palabra si el texto no cambió', () {
      final r = segmentosEditados(originales, ['hola mundo', 'chau']);
      expect((r.first['palabras']! as List), hasLength(2));
    });

    test('descarta tiempos por palabra si el texto cambió y omite vacíos', () {
      final r = segmentosEditados(originales, ['hola gente', '  ']);
      expect(r, hasLength(1));
      expect(r.first['texto'], 'hola gente');
      expect(r.first['palabras'], isEmpty);
      expect(r.first['inicio'], 1.0);
    });
  });

  group('Avisos', () {
    Aviso aviso(String id, {bool leido = false}) => Aviso(
      id: id,
      procesoId: 'p$id',
      estado: 'COMPLETED',
      creadaEn: DateTime(2026),
      leidaEn: leido ? DateTime(2026) : null,
    );

    test('detecta solo los avisos nuevos sin leer', () {
      final nuevos = avisosNuevos(
        [aviso('1')],
        [aviso('1'), aviso('2'), aviso('3', leido: true)],
      );
      expect(nuevos.map((a) => a.id), ['2']);
    });

    test('soporta avisos generales sin proceso_id ni estado', () {
      final general = Aviso.desdeJson({
        'id': 'n-prueba',
        'tipo': 'PRUEBA',
        'titulo': 'Notificaciones activadas',
        'cuerpo': 'Aviso de verificación.',
        'enlace': '/perfil',
        'proceso_id': null,
        'proyecto_id': null,
        'estado': null,
        'creada_en': '2026-12-21T07:00:00Z',
        'leida_en': null,
      });
      expect(general.tieneProceso, isFalse);
      expect(general.procesoId, isNull);
      expect(general.estado, isNull);
      expect(general.titulo, 'Notificaciones activadas');
      expect(general.cuerpo, 'Aviso de verificación.');
    });

    test('serializa preferencias de avisos', () {
      final pref = PreferenciasAvisos.desdeJson({
        'push_habilitado': true,
        'tipos_silenciados': ['PROCESO_COMPLETADO'],
        'tipos_disponibles': ['PROCESO_COMPLETADO', 'PROCESO_FALLIDO'],
      });
      expect(pref.pushHabilitado, isTrue);
      expect(pref.tiposSilenciados, {'PROCESO_COMPLETADO'});
      expect(pref.aJson()['tipos_silenciados'], ['PROCESO_COMPLETADO']);
    });

    test('extrae procesoId desde enlaces FCM del backend', () {
      expect(
        procesoIdDesdeEnlace('/proyectos/p1/procesos?proceso=job-42'),
        'job-42',
      );
      expect(procesoIdDesdeEnlace('/procesos/job-99'), 'job-99');
      expect(procesoIdDesdeEnlace('/perfil'), isNull);
      expect(procesoIdDesdeEnlace('/'), isNull);
      expect(procesoIdDesdeEnlace(null), isNull);

      const entrante = AvisoPushEntrante(
        id: 'a1',
        titulo: 'Terminó: Karaoke',
        cuerpo: 'Toca para ver el resultado.',
        tipo: 'PROCESO_COMPLETADO',
        enlace: '/proyectos/p1/procesos?proceso=job-77',
      );
      expect(entrante.procesoIdEfectivo, 'job-77');
    });
  });

  group('Archivos', () {
    test('valida tipo y tamaño de subida', () {
      const audio = CategoriaSubida.audio;
      expect(validarArchivoSubida(audio, 'audio/mpeg', 1000), isNull);
      expect(validarArchivoSubida(audio, 'application/pdf', 1000), isNotNull);
      expect(
        validarArchivoSubida(
          CategoriaSubida.video,
          'video/mp4',
          tamanoMaximoSubida + 1,
        ),
        isNotNull,
      );
      expect(
        validarArchivoSubida(CategoriaSubida.video, 'video/mp4', 0),
        isNotNull,
      );
    });

    test('cada categoría acepta solo sus formatos', () {
      expect(CategoriaSubida.fotoRostro.aceptaMime('image/jpeg'), isTrue);
      expect(CategoriaSubida.fotoRostro.aceptaMime('video/mp4'), isFalse);
      expect(CategoriaSubida.grabacion.aceptaMime('audio/mp4'), isTrue);
      expect(CategoriaSubida.grabacion.aceptaMime('video/mp4'), isTrue);
      expect(CategoriaSubida.portada.tipoActivo, 'PROJECT_COVER_IMAGE');
      expect(CategoriaSubida.paraMime('video/mp4'), CategoriaSubida.video);
      expect(CategoriaSubida.paraMime('audio/wav'), CategoriaSubida.audio);
    });

    test('deduce el MIME por la extensión', () {
      expect(tipoMimeDesdeNombre('tema.MP3'), 'audio/mpeg');
      expect(tipoMimeDesdeNombre('toma.mp4'), 'video/mp4');
      expect(tipoMimeDesdeNombre('sin_extension'), 'application/octet-stream');
    });
  });

  test('formatos', () {
    expect(formatoTamano(1536), '2 KB');
    expect(formatoDuracion(125), '2:05');
  });

  group('Reglas de perfil', () {
    test('valida teléfono opcional y política de contraseña', () {
      expect(validarTelefonoPerfil('+591 700-12345'), isNull);
      expect(validarTelefonoPerfil('   '), isNull);
      expect(validarTelefonoPerfil('invalido#abc'), isNotNull);

      expect(validarNuevaContrasena('Segura2026'), isNull);
      expect(validarNuevaContrasena('corta1'), isNotNull);
      expect(validarNuevaContrasena('sololetras'), isNotNull);
    });
  });

  group('Asistente flotante', () {
    test('parsea evento SSE de acciones confirmables y entrega chips', () {
      final paso = pasoDesdeEvento('acciones', {
        'acciones': [
          {
            'tipo': 'reintentar_proceso',
            'titulo': 'Reintentar karaoke',
            'descripcion': 'Reencola el proceso.',
            'parametros': {'proceso_id': 'j1'},
          },
        ],
      });
      expect(paso, isA<AccionesRespuesta>());
      final lista = (paso! as AccionesRespuesta).acciones;
      expect(lista, hasLength(1));
      expect(lista.first.tipo, 'reintentar_proceso');
      expect(chipsPorPantallaAsistente('karaoke'), isNotEmpty);
      expect(esProveedorRespaldo('respaldo_local'), isTrue);
    });
  });
}
