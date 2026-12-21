import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:tiluchi_movil/app/app.dart';
import 'package:tiluchi_movil/app/dependencias.dart';
import 'package:tiluchi_movil/compartido/sesion/almacen_seguro.dart';
import 'package:tiluchi_movil/features/notificaciones/datos/avisos_locales.dart';
import 'package:tiluchi_movil/features/notificaciones/datos/push_fcm.dart';
import 'package:tiluchi_movil/features/notificaciones/dominio/aviso.dart';

class AvisosFalsos extends AvisosLocales {
  @override
  Future<void> iniciar(void Function(String procesoId) alTocar) async {}

  @override
  Future<void> mostrar(Aviso aviso) async {}

  @override
  Future<void> mostrarPush(AvisoPushEntrante push) async {}

  @override
  Future<bool> pedirPermiso() async => true;

  @override
  Future<bool> permisoConcedido() async => true;
}

Dependencias dependencias(AlmacenSeguroMemoria almacen) => Dependencias.crear(
  almacen: almacen,
  avisos: AvisosFalsos(),
  push: ServicioPushNulo(),
  transporte: MockClient((_) async => http.Response('[]', 200)),
);

void main() {
  testWidgets('sin servidor guardado pide la dirección', (tester) async {
    await tester.pumpWidget(
      TiluchiApp(dependencias: dependencias(AlmacenSeguroMemoria())),
    );
    await tester.pumpAndSettle();
    expect(find.text('Dirección del backend'), findsOneWidget);
  });

  testWidgets('con servidor y sin sesión muestra el ingreso', (tester) async {
    final almacen = AlmacenSeguroMemoria()..servidor = 'http://127.0.0.1:8000';
    await tester.pumpWidget(TiluchiApp(dependencias: dependencias(almacen)));
    await tester.pumpAndSettle();
    expect(find.text('Iniciar sesión'), findsOneWidget);
    await tester.tap(find.text('Iniciar sesión'));
    await tester.pump();
    expect(find.text('Ingresa tu correo.'), findsOneWidget);
    expect(find.byType(TextFormField), findsNWidgets(2));
  });
}
