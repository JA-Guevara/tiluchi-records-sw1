import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:tiluchi_movil/compartido/red/cliente_api.dart';
import 'package:tiluchi_movil/compartido/red/errores.dart';
import 'package:tiluchi_movil/compartido/sesion/almacen_seguro.dart';
import 'package:tiluchi_movil/compartido/sesion/sesion.dart';

Future<Sesion> sesionLista(AlmacenSeguroMemoria almacen) async {
  almacen.servidor = 'http://192.168.1.10:8000';
  final sesion = Sesion(almacen);
  await sesion.cargar();
  return sesion;
}

http.Response json(
  Object cuerpo,
  int estado, {
  Map<String, String>? cabeceras,
}) => http.Response(
  jsonEncode(cuerpo),
  estado,
  headers: {'content-type': 'application/json', ...?cabeceras},
);

void main() {
  group('extraerCookieRenovacion', () {
    test('lee el valor de Set-Cookie', () {
      expect(
        ClienteApi.extraerCookieRenovacion(
          'tiluchi_refresh_token=abc.123-XYZ; HttpOnly; Path=/api/v1/auth; SameSite=lax',
        ),
        'abc.123-XYZ',
      );
    });

    test('detecta la cookie borrada', () {
      expect(
        ClienteApi.extraerCookieRenovacion(
          'tiluchi_refresh_token=""; expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; Path=/api/v1/auth',
        ),
        '',
      );
    });

    test('ignora otras cookies', () {
      expect(ClienteApi.extraerCookieRenovacion('otra=1; Path=/'), isNull);
      expect(ClienteApi.extraerCookieRenovacion(null), isNull);
    });
  });

  test('normaliza la dirección del servidor', () {
    expect(
      Sesion.normalizarServidor(' 192.168.1.10:8000/ '),
      'http://192.168.1.10:8000',
    );
    expect(Sesion.normalizarServidor('https://api.x.bo'), 'https://api.x.bo');
  });

  test(
    'reescribe URL firmadas de localhost con el servidor configurado',
    () async {
      final sesion = await sesionLista(AlmacenSeguroMemoria());
      final api = ClienteApi(
        sesion,
        cliente: MockClient((_) async => http.Response('', 200)),
      );
      expect(
        api
            .urlFirmada(
              'http://localhost:8000/api/v1/almacenamiento/subir?firma=x',
            )
            .toString(),
        'http://192.168.1.10:8000/api/v1/almacenamiento/subir?firma=x',
      );
      expect(
        api.urlFirmada('https://s3.amazonaws.com/b/o?X-Amz=1').toString(),
        'https://s3.amazonaws.com/b/o?X-Amz=1',
      );
      expect(
        api.urlFirmada('/api/v1/almacenamiento/descargar?k=1').toString(),
        'http://192.168.1.10:8000/api/v1/almacenamiento/descargar?k=1',
      );
    },
  );

  test(
    'guarda la renovación al iniciar sesión y la envía solo a /auth',
    () async {
      final almacen = AlmacenSeguroMemoria();
      final sesion = await sesionLista(almacen);
      final vistas = <http.BaseRequest>[];
      final api = ClienteApi(
        sesion,
        cliente: MockClient((r) async {
          vistas.add(r);
          if (r.url.path == '/api/v1/auth/sesion') {
            return json(
              {'access_token': 'a1', 'usuario': {}},
              200,
              cabeceras: {
                'set-cookie':
                    'tiluchi_refresh_token=r1; HttpOnly; Path=/api/v1/auth',
              },
            );
          }
          return json([], 200);
        }),
      );
      await api.post('/api/v1/auth/sesion', cuerpo: {}, autenticado: false);
      expect(almacen.renovacion, 'r1');
      await api.get('/api/v1/proyectos');
      expect(vistas.last.headers.containsKey('Cookie'), isFalse);
    },
  );

  test('ante un 401 renueva una vez y repite la solicitud', () async {
    final almacen = AlmacenSeguroMemoria()..renovacion = 'r1';
    final sesion = await sesionLista(almacen);
    sesion.actualizarAcceso('vencido');
    var renovaciones = 0;
    final api = ClienteApi(
      sesion,
      cliente: MockClient((r) async {
        if (r.url.path == '/api/v1/auth/renovar') {
          renovaciones++;
          expect(r.headers['Cookie'], 'tiluchi_refresh_token=r1');
          return json(
            {'access_token': 'nuevo'},
            200,
            cabeceras: {
              'set-cookie': 'tiluchi_refresh_token=r2; Path=/api/v1/auth',
            },
          );
        }
        if (r.headers['Authorization'] == 'Bearer nuevo') {
          return json({'ok': true}, 200);
        }
        return json({'codigo': 'TOKEN_EXPIRED', 'mensaje': 'Vencido'}, 401);
      }),
    );
    final r = await api.get('/api/v1/usuarios/me');
    expect(r, {'ok': true});
    expect(renovaciones, 1);
    expect(almacen.renovacion, 'r2');
  });

  test('si la renovación falla cierra la sesión', () async {
    final almacen = AlmacenSeguroMemoria()..renovacion = 'r1';
    final sesion = await sesionLista(almacen);
    final api = ClienteApi(
      sesion,
      cliente: MockClient(
        (r) async => json({'codigo': 'X', 'mensaje': 'No'}, 401),
      ),
    );
    await expectLater(
      api.get('/api/v1/proyectos'),
      throwsA(
        isA<ErrorApi>().having(
          (e) => e.tipo,
          'tipo',
          TipoErrorApi.noAutorizado,
        ),
      ),
    );
    expect(almacen.renovacion, isNull);
    expect(sesion.estado, EstadoSesion.sinSesion);
  });

  test('traduce el formato de error del backend', () {
    final e = ErrorApi.desdeRespuesta(409, {
      'codigo': 'JOB_NOT_WAITING_USER',
      'mensaje':
          'Solo puedes editar la letra cuando el proceso está esperando revisión.',
    });
    expect(e.tipo, TipoErrorApi.conflicto);
    expect(e.codigo, 'JOB_NOT_WAITING_USER');
    final v = ErrorApi.desdeRespuesta(422, {
      'detail': [
        {'msg': 'field required'},
      ],
    });
    expect(v.mensaje, contains('field required'));
  });
}
