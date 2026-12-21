import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:tiluchi_movil/compartido/red/cliente_api.dart';
import 'package:tiluchi_movil/compartido/sesion/almacen_seguro.dart';
import 'package:tiluchi_movil/compartido/sesion/sesion.dart';
import 'package:tiluchi_movil/features/notificaciones/datos/avisos_locales.dart';
import 'package:tiluchi_movil/features/notificaciones/datos/notificaciones_api.dart';
import 'package:tiluchi_movil/features/notificaciones/datos/push_fcm.dart';
import 'package:tiluchi_movil/features/notificaciones/dominio/aviso.dart';
import 'package:tiluchi_movil/features/notificaciones/presentacion/notificaciones_controlador.dart';

class _AvisosEspia extends AvisosLocales {
  final List<String> mostradosLocal = [];
  final List<String> mostradosPush = [];
  bool concedido = true;

  @override
  Future<void> iniciar(void Function(String procesoId) alTocar) async {}

  @override
  Future<void> mostrar(Aviso aviso) async {
    mostradosLocal.add(aviso.id);
  }

  @override
  Future<void> mostrarPush(AvisoPushEntrante push) async {
    mostradosPush.add(push.id);
  }

  @override
  Future<bool> pedirPermiso() async => concedido;

  @override
  Future<bool> permisoConcedido() async => concedido;
}

class _PushFalso implements ServicioPushFcm {
  _PushFalso(this.token);

  final String? token;

  @override
  bool get disponible => true;

  @override
  Future<void> iniciar({
    required void Function(AvisoPushEntrante push) alRecibirEnPrimerPlano,
    required void Function(AvisoPushEntrante push) alAbrirDesdePush,
    required Future<void> Function(String token) alRenovarToken,
  }) async {}

  @override
  Future<bool> pedirPermiso() async => true;

  @override
  Future<String?> obtenerToken() async => token;

  @override
  Future<void> cerrar() async {}
}

void main() {
  test(
    'registra, da de baja token FCM y evita duplicados en primer plano',
    () async {
      final peticiones = <Map<String, Object?>>[];
      final almacen = AlmacenSeguroMemoria()
        ..servidor = 'http://127.0.0.1:8000';
      final sesion = Sesion(almacen);
      await sesion.cargar();
      sesion.iniciar(
        'jwt-valido-1234567890',
        const UsuarioSesion(
          id: 'u1',
          nombre: 'Ana',
          correo: 'ana@test.com',
          rol: 'USER',
        ),
      );

      var devolviendoAviso = false;
      final cliente = ClienteApi(
        sesion,
        cliente: MockClient((req) async {
          peticiones.add({
            'method': req.method,
            'path': req.url.path,
            'body': req.body.isEmpty ? null : jsonDecode(req.body),
          });
          if (req.url.path.endsWith('/notificaciones/dispositivos')) {
            return http.Response(
              jsonEncode({
                'id': 'd1',
                'canal': 'FCM',
                'plataforma': 'android',
                'nombre': 'Celular Android',
                'creado_en': '2026-12-21T08:00:00Z',
                'ultimo_uso_en': null,
              }),
              201,
            );
          }
          if (req.url.path.endsWith('/notificaciones/dispositivos/baja')) {
            return http.Response('', 204);
          }
          if (req.url.path.endsWith('/notificaciones')) {
            final lista = devolviendoAviso
                ? [
                    {
                      'id': 'a-push-1',
                      'tipo': 'PROCESO_COMPLETADO',
                      'titulo': 'Terminó: Karaoke',
                      'cuerpo': 'Toca para ver el resultado.',
                      'enlace': '/proyectos/p1/procesos?proceso=j1',
                      'proceso_id': 'j1',
                      'proyecto_id': 'p1',
                      'estado': 'COMPLETED',
                      'creada_en': '2026-12-21T08:05:00Z',
                      'leida_en': null,
                    },
                  ]
                : <Object>[];
            return http.Response(jsonEncode(lista), 200);
          }
          return http.Response('{}', 200);
        }),
      );

      final avisos = _AvisosEspia();
      final controlador = NotificacionesControlador(
        NotificacionesApi(cliente),
        avisos,
        push: _PushFalso('fcm-token-real-de-prueba-123456'),
      );

      // 1. Primera carga vacía y registro FCM
      await controlador.cargar();
      final ok = await controlador.registrarPushSiProcede();
      expect(ok, isTrue);
      expect(controlador.pushRegistrado, isTrue);
      final reg = peticiones.firstWhere(
        (p) => p['path'] == '/api/v1/notificaciones/dispositivos',
      );
      expect(reg['body'], {
        'canal': 'FCM',
        'destino': 'fcm-token-real-de-prueba-123456',
        'plataforma': 'android',
        'nombre': 'Celular Android',
      });

      // 2. Push en primer plano: muestra una sola vez (no duplica al recargar bandeja)
      devolviendoAviso = true;
      await controlador.alRecibirPushPrimerPlano(
        const AvisoPushEntrante(
          id: 'a-push-1',
          titulo: 'Terminó: Karaoke',
          cuerpo: 'Toca para ver el resultado.',
          enlace: '/proyectos/p1/procesos?proceso=j1',
        ),
      );
      expect(avisos.mostradosPush, ['a-push-1']);
      expect(avisos.mostradosLocal, isEmpty);

      // 3. Baja al cerrar sesión
      await controlador.darDeBajaPush();
      expect(controlador.pushRegistrado, isFalse);
      final baja = peticiones.firstWhere(
        (p) => p['path'] == '/api/v1/notificaciones/dispositivos/baja',
      );
      expect(baja['body'], {'destino': 'fcm-token-real-de-prueba-123456'});
    },
  );
}
