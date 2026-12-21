import 'package:flutter_test/flutter_test.dart';
import 'package:tiluchi_movil/compartido/cache/cache_local.dart';
import 'package:tiluchi_movil/features/archivos/dominio/activo.dart';
import 'package:tiluchi_movil/features/asistente/dominio/conversacion.dart';
import 'package:tiluchi_movil/features/karaoke/dominio/plantilla_karaoke.dart';
import 'package:tiluchi_movil/features/proyectos/dominio/proyecto.dart';
import 'package:tiluchi_movil/features/reemplazo_facial/dominio/reemplazo.dart';
import 'package:tiluchi_movil/features/videoclip/dominio/escena.dart';

void main() {
  group('Karaoke', () {
    test('serializa las 3 plantillas de estilo al contrato del backend', () {
      expect(plantillasKaraoke.map((p) => p.id), [
        'clasico',
        'neon',
        'minimal',
      ]);
      final neon = plantillaKaraokePorId('neon');
      final json = neon.aEstiloJson();
      expect(json['posicion'], 'centro');
      expect(json['color_primario'], '#34D399');
      expect(json['tipo_fondo'], 'color');
      expect(plantillaKaraokePorId('otro').id, 'clasico');
    });
  });

  group('Reemplazo facial', () {
    test('lee el análisis de rostros del resultado del proceso', () {
      final a = AnalisisRostros.desdeResultado({
        'video_activo_id': 'v1',
        'rostros': [
          {
            'id': 0,
            'frame_referencia': 12,
            'posicion_rostro': 1,
            'miniatura_activo_id': 'm1',
          },
        ],
      });
      expect(a!.videoActivoId, 'v1');
      expect(a.rostros.single.frameReferencia, 12);
      expect(AnalisisRostros.desdeResultado({'rostros': []}), isNull);
    });

    test('exige consentimiento, video y al menos un par', () {
      expect(
        validarReemplazo(
          consentimientoId: null,
          videoActivoId: 'v',
          pares: const [],
        ),
        isNotNull,
      );
      expect(
        validarReemplazo(
          consentimientoId: 'c',
          videoActivoId: 'v',
          pares: const [ParReemplazo('f', 0, 0)],
        ),
        isNull,
      );
    });

    test('solo envía pares cuando hay varios rostros', () {
      final uno = cuerpoReemplazo(
        videoActivoId: 'v',
        consentimientoId: 'c',
        pares: const [ParReemplazo('f1', 3, 0)],
        calidad: 'rapida',
      );
      expect(uno.containsKey('pares'), isFalse);
      expect(uno['frame_referencia'], 3);
      final varios = cuerpoReemplazo(
        videoActivoId: 'v',
        consentimientoId: 'c',
        pares: const [ParReemplazo('f1', 3, 0), ParReemplazo('f2', 3, 1)],
        calidad: 'alta',
      );
      expect((varios['pares']! as List).length, 2);
    });
  });

  group('Videoclip', () {
    Escena escena({double inicio = 0, double fin = 5, String? generada}) =>
        Escena(
          titulo: 'Inicio',
          promptVisual: 'ciudad de noche',
          inicio: inicio,
          fin: fin,
          imagenGeneradaActivoId: generada,
        );

    test('lee y serializa escenas', () {
      final e = Escena.desdeJson({
        'titulo': 'A',
        'prompt_visual': 'p',
        'inicio_segundos': 1,
        'fin_segundos': 4.5,
        'movimiento': 'raro',
      });
      expect(e.movimiento, 'zoom');
      expect(e.fin, 4.5);
      expect(e.aJson()['inicio_segundos'], 1.0);
    });

    test('valida el guion', () {
      expect(validarEscenas(const []), isNotNull);
      expect(validarEscenas([escena(inicio: 5, fin: 5)]), isNotNull);
      expect(validarEscenas([escena()]), isNull);
    });

    test('detecta la etapa de revisión', () {
      expect(etapaRevision({}, [escena()]), EtapaRevision.guion);
      expect(
        etapaRevision({'etapa_revision': 'imagenes'}, [escena()]),
        EtapaRevision.imagenes,
      );
      expect(
        etapaRevision({'guion_aprobado': true}, [escena(generada: 'img')]),
        EtapaRevision.imagenes,
      );
    });

    test('reparte las ideas a lo largo de la canción', () {
      final r = distribuirEscenas([
        escena(),
        escena(),
        escena(),
        escena(),
      ], 120)!;
      expect(r.map((e) => e.inicio), [0, 30, 60, 90]);
      expect(r.last.fin, 120);
      expect(distribuirEscenas([escena()], null), isNull);
    });
  });

  group('Asistente', () {
    test('traduce los eventos del flujo', () {
      final inicio = pasoDesdeEvento('inicio', {
        'conversacion_id': 'c1',
        'proveedor': 'ollama',
      });
      expect(inicio, isA<InicioRespuesta>());
      expect((inicio! as InicioRespuesta).conversacionId, 'c1');
      final token = pasoDesdeEvento('token', {'texto': 'Hola'});
      expect((token! as FragmentoRespuesta).texto, 'Hola');
      expect(pasoDesdeEvento('fin', {}), isA<FinRespuesta>());
      expect(pasoDesdeEvento('ping', {}), isNull);
    });

    test('reconoce el rol del mensaje y arma el texto de publicación', () {
      expect(
        MensajeChat.desdeJson({'rol': 'user', 'contenido': 'x'}).deUsuario,
        isTrue,
      );
      expect(
        MensajeChat.desdeJson({'rol': 'assistant', 'contenido': 'y'}).deUsuario,
        isFalse,
      );
      final p = Publicacion.desdeJson({
        'titulo': 'Tema',
        'descripcion': 'Desc',
        'etiquetas': ['rock', '#bolivia'],
      });
      expect(p.textoCompleto, contains('#rock #bolivia'));
    });
  });

  group('Proyectos', () {
    test('lee el resumen del panel', () {
      final r = ResumenPanel.desdeJson({
        'total_proyectos': 3,
        'total_activos': 10,
        'procesos_activos': 1,
        'procesos_completados': 7,
      });
      expect(r.totalProyectos, 3);
      expect(r.procesosCompletados, 7);
    });

    test('valida el título', () {
      expect(validarTituloProyecto(''), isNotNull);
      expect(validarTituloProyecto('x' * 151), isNotNull);
      expect(validarTituloProyecto('Mi tema'), isNull);
    });

    test('serializa proyecto y persiste en caché local (MOV-03)', () async {
      final cache = CacheLocalMemoria();
      const p = Proyecto(
        id: 'p9',
        titulo: 'Balada Demo',
        descripcion: 'Acústica',
      );
      await cache.guardar('proyectos_lista', [p.aJson()]);
      final entrada = await cache.leer('proyectos_lista');
      expect(entrada, isNotNull);
      final lista = entrada!.datos! as List<Object?>;
      final leido = Proyecto.desdeJson(lista.first! as Map<String, dynamic>);
      expect(leido.id, 'p9');
      expect(leido.titulo, 'Balada Demo');
    });
  });

  test('valida el recorte de un archivo', () {
    expect(validarRecorte(0, 0.5, 10), isNotNull);
    expect(validarRecorte(2, 20, 10), isNotNull);
    expect(validarRecorte(2, 8, 10), isNull);
  });
}
