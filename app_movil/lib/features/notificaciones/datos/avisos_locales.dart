import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

import '../dominio/aviso.dart';

/// Notificaciones del sistema mostradas por la propia app.
///
/// Mientras el backend no envíe push (FCM, fase 6), la app consulta la bandeja
/// y muestra aquí los avisos nuevos. Con la app cerrada no llegan: para eso
/// hace falta FCM.
class AvisosLocales {
  AvisosLocales({FlutterLocalNotificationsPlugin? plugin})
    : _plugin = plugin ?? FlutterLocalNotificationsPlugin();

  final FlutterLocalNotificationsPlugin _plugin;
  bool _listo = false;

  static const _canalAndroid = AndroidNotificationChannel(
    'procesos',
    'Procesos',
    description: 'Avisos cuando un proceso termina, falla o espera revisión.',
    importance: Importance.high,
  );

  static const _canal = AndroidNotificationDetails(
    'procesos',
    'Procesos',
    channelDescription:
        'Avisos cuando un proceso termina, falla o espera revisión.',
    importance: Importance.high,
    priority: Priority.high,
  );

  /// [alTocar] recibe el id del proceso del aviso tocado.
  Future<void> iniciar(void Function(String procesoId) alTocar) async {
    if (_listo || kIsWeb) return;
    await _plugin.initialize(
      settings: const InitializationSettings(
        android: AndroidInitializationSettings('@mipmap/ic_launcher'),
      ),
      onDidReceiveNotificationResponse: (respuesta) {
        final procesoId = respuesta.payload;
        if (procesoId != null && procesoId.isNotEmpty) alTocar(procesoId);
      },
    );
    final android = _plugin
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >();
    await android?.createNotificationChannel(_canalAndroid);
    _listo = true;
  }

  /// Android 13+ (RNF-M01): se pide solo cuando el usuario activa los avisos.
  Future<bool> pedirPermiso() async {
    final android = _plugin
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >();
    return await android?.requestNotificationsPermission() ?? false;
  }

  Future<bool> permisoConcedido() async {
    final android = _plugin
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >();
    return await android?.areNotificationsEnabled() ?? false;
  }

  /// Sin datos sensibles (RNF-M06): solo el título y el tipo de aviso.
  Future<void> mostrar(Aviso aviso) async {
    if (!_listo) return;
    await _plugin.show(
      id: aviso.id.hashCode & 0x7fffffff,
      title: aviso.titulo,
      body: aviso.cuerpo,
      notificationDetails: const NotificationDetails(android: _canal),
      payload: aviso.procesoId ?? procesoIdDesdeEnlace(aviso.enlace),
    );
  }

  /// Muestra un mensaje FCM recibido con la app en primer plano.
  Future<void> mostrarPush(AvisoPushEntrante push) async {
    if (!_listo) return;
    await _plugin.show(
      id: push.id.hashCode & 0x7fffffff,
      title: push.titulo,
      body: push.cuerpo,
      notificationDetails: const NotificationDetails(android: _canal),
      payload: push.procesoIdEfectivo,
    );
  }
}
