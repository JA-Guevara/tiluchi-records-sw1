import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';

import '../dominio/aviso.dart';

/// Manejador de mensajes FCM cuando la app está en segundo plano o cerrada.
/// En Android, las notificaciones con bloque `notification` las muestra el SO;
/// este punto de entrada mantiene Firebase listo para mensajes de datos.
@pragma('vm:entry-point')
Future<void> manejadorFcmSegundoPlano(RemoteMessage mensaje) async {
  if (Firebase.apps.isEmpty) {
    try {
      await Firebase.initializeApp();
    } catch (_) {}
  }
}

/// Puerto de notificaciones push nativas (DIP): permite sustituir Firebase en tests.
abstract class ServicioPushFcm {
  bool get disponible;

  Future<void> iniciar({
    required void Function(AvisoPushEntrante push) alRecibirEnPrimerPlano,
    required void Function(AvisoPushEntrante push) alAbrirDesdePush,
    required Future<void> Function(String token) alRenovarToken,
  });

  Future<bool> pedirPermiso();

  Future<String?> obtenerToken();

  Future<void> cerrar();
}

/// Implementación inerte usada en pruebas unitarias/widget o plataformas sin FCM.
class ServicioPushNulo implements ServicioPushFcm {
  @override
  bool get disponible => false;

  @override
  Future<void> iniciar({
    required void Function(AvisoPushEntrante push) alRecibirEnPrimerPlano,
    required void Function(AvisoPushEntrante push) alAbrirDesdePush,
    required Future<void> Function(String token) alRenovarToken,
  }) async {}

  @override
  Future<bool> pedirPermiso() async => false;

  @override
  Future<String?> obtenerToken() async => null;

  @override
  Future<void> cerrar() async {}
}

/// Adaptador real de Firebase Cloud Messaging para Android (Fase 6, MRF-14/15).
class ServicioPushFirebase implements ServicioPushFcm {
  bool _disponible = false;
  bool _iniciado = false;
  StreamSubscription<RemoteMessage>? _subPrimerPlano;
  StreamSubscription<RemoteMessage>? _subAlAbrir;
  StreamSubscription<String>? _subToken;

  @override
  bool get disponible => _disponible;

  @override
  Future<void> iniciar({
    required void Function(AvisoPushEntrante push) alRecibirEnPrimerPlano,
    required void Function(AvisoPushEntrante push) alAbrirDesdePush,
    required Future<void> Function(String token) alRenovarToken,
  }) async {
    if (_iniciado || kIsWeb) return;
    _iniciado = true;
    try {
      if (Firebase.apps.isEmpty) {
        await Firebase.initializeApp();
      }
      _disponible = true;
    } catch (error) {
      debugPrint('FCM desactivado (Firebase no configurado): $error');
      _disponible = false;
      return;
    }

    FirebaseMessaging.onBackgroundMessage(manejadorFcmSegundoPlano);

    final fcm = FirebaseMessaging.instance;
    _subPrimerPlano = FirebaseMessaging.onMessage.listen((mensaje) {
      alRecibirEnPrimerPlano(_desdeMensaje(mensaje));
    });
    _subAlAbrir = FirebaseMessaging.onMessageOpenedApp.listen((mensaje) {
      alAbrirDesdePush(_desdeMensaje(mensaje));
    });
    // CanalFCM usa tokens de registro FCM estándar (no FID opt-in).
    // ignore: deprecated_member_use
    _subToken = fcm.onTokenRefresh.listen((token) {
      if (token.trim().isNotEmpty) {
        unawaited(alRenovarToken(token.trim()));
      }
    });

    try {
      final inicial = await fcm.getInitialMessage();
      if (inicial != null) {
        alAbrirDesdePush(_desdeMensaje(inicial));
      }
    } catch (_) {}
  }

  @override
  Future<bool> pedirPermiso() async {
    if (!_disponible) return false;
    try {
      final ajustes = await FirebaseMessaging.instance.requestPermission(
        alert: true,
        badge: true,
        sound: true,
      );
      return ajustes.authorizationStatus == AuthorizationStatus.authorized ||
          ajustes.authorizationStatus == AuthorizationStatus.provisional;
    } catch (_) {
      return false;
    }
  }

  @override
  Future<String?> obtenerToken() async {
    if (!_disponible) return null;
    try {
      // CanalFCM usa tokens de registro FCM estándar (no FID opt-in).
      // ignore: deprecated_member_use
      final token = await FirebaseMessaging.instance.getToken();
      if (token == null || token.trim().isEmpty) return null;
      return token.trim();
    } catch (error) {
      debugPrint('No se pudo obtener token FCM: $error');
      return null;
    }
  }

  @override
  Future<void> cerrar() async {
    await _subPrimerPlano?.cancel();
    await _subAlAbrir?.cancel();
    await _subToken?.cancel();
    _subPrimerPlano = null;
    _subAlAbrir = null;
    _subToken = null;
  }

  AvisoPushEntrante _desdeMensaje(RemoteMessage mensaje) {
    final datos = mensaje.data;
    final id = (datos['aviso_id'] ?? mensaje.messageId ?? '').toString().trim();
    final titulo =
        mensaje.notification?.title ??
        (datos['titulo']?.toString()) ??
        'TiluchiRecords';
    final cuerpo =
        mensaje.notification?.body ?? (datos['cuerpo']?.toString()) ?? '';
    return AvisoPushEntrante(
      id: id.isNotEmpty ? id : DateTime.now().millisecondsSinceEpoch.toString(),
      titulo: titulo,
      cuerpo: cuerpo,
      tipo: (datos['tipo'] ?? 'AVISO').toString(),
      enlace: datos['enlace']?.toString(),
      procesoId: datos['proceso_id']?.toString(),
    );
  }
}
