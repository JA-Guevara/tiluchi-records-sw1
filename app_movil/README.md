# App móvil TiluchiRecords (Flutter, Android)

App de acompañamiento del estudio: proyectos, subir o grabar material desde el
celular, karaoke, reemplazo facial, videoclip con IA, asistente creativo,
seguir el avance en vivo, revisar letra, guion e imágenes, ver y compartir
resultados, y bandeja de avisos. **No procesa nada en el celular:** toda la IA
sigue en la PC. Requisitos en el documento «App móvil y notificaciones push».

## Requisitos

- Flutter 3.47.5 (estable) y Android Studio con un SDK de Android.
- Backend y worker encendidos (ver `backend/README.md`).

## Puesta en marcha

```powershell
cd app_movil
flutter pub get
flutter analyze
flutter test
flutter run            # con un celular conectado por USB o un emulador
```

### Cómo llega el celular al backend (MRF-04)

La primera pantalla pide la dirección del servidor y la prueba contra `/salud`.

| Conexión | Qué hacer | Dirección en la app |
| --- | --- | --- |
| USB | `adb reverse tcp:8000 tcp:8000` | `http://127.0.0.1:8000` |
| Wi-Fi | backend con `--host 0.0.0.0`, misma red | `http://<IP de la PC>:8000` |
| Emulador | nada | `http://10.0.2.2:8000` |

HTTP sin TLS en la red local (Wi-Fi) está habilitado únicamente en compilaciones
`debug` (`android/app/src/debug/res/xml/network_security_config.xml`). En `release`
(`android/app/src/main/res/xml/network_security_config.xml`) solo se permite HTTP
hacia `127.0.0.1`, `localhost` y `10.0.2.2`, exigiendo `https` para cualquier servidor público.

## Estructura (Clean Architecture por features)

```
lib/
  main.dart
  app/            raíz de composición: dependencias, rutas, tema, inicio y detalle del proyecto
  compartido/     cliente HTTP, SSE, transferencias firmadas, sesión, formato, widgets, nombres de rutas
  features/
    acceso/ proyectos/ archivos/ procesos/ karaoke/ notificaciones/ perfil/
    reemplazo_facial/ videoclip/ asistente/
      datos/         llamadas a la API
      dominio/       modelos y reglas puras (Dart puro)
      presentacion/  pantallas y controladores (ChangeNotifier)
```

Reglas (vigiladas por `test/arquitectura_test.dart` y `.\verificar-todo.ps1`):

1. Toda feature implementa `datos/`, `dominio/` y `presentacion/`.
2. Una feature no importa a otra: para abrir la pantalla de otra feature navega
   por nombre (`compartido/rutas.dart`) y `app/rutas.dart` la resuelve.
3. `compartido/` no importa features ni `app/`.
4. `dominio/` es Dart puro.
5. `datos/` no depende de `presentacion/` ni de `package:flutter/material.dart`.
6. `presentacion/` no importa `ClienteApi` directamente: usa `datos/`.
7. Ninguna feature usa `package:http`: todo pasa por `compartido/red/`.

## Sesión (RNF-M02)

- El token de acceso vive solo en memoria.
- El backend entrega la renovación en la cookie `httpOnly`
  `tiluchi_refresh_token` (ruta `/api/v1/auth`). La app la lee de `Set-Cookie`,
  la guarda cifrada con `flutter_secure_storage` y la reenvía solo a
  `/api/v1/auth/*`, igual que un navegador. Ante un 401 renueva una vez y
  repite la solicitud. Así funciona **sin cambiar el backend**.
- Al abrir la app, si hay renovación guardada, entra directamente.

## Qué cubre y qué falta

| Requisito | Estado |
| --- | --- |
| MRF-01 a MRF-04 acceso, sesión, recuperación y servidor | Hecho, incluido cerrar sesión en todos los dispositivos |
| MRF-05 proyectos | Hecho (listar, buscar, crear, editar, duplicar, portada, eliminar y resumen del panel) |
| MRF-06 subir audio o video (grabar, galería, archivos) con progreso, reintento y aviso de datos móviles | Hecho, incluido grabar audio o una toma de voz desde la app y subir fotos de rostro y portadas |
| MRF-07 / MRF-08 reproducir, descargar y compartir | Hecho |
| MRF-09 / MRF-10 karaoke y revisión de letra | Hecho, más mezclar mi voz con la pista y recortar audio o video |
| MRF-13 procesos con avance en vivo (SSE), cancelar y reintentar | Hecho |
| MRF-16 bandeja de avisos, preferencias, marcar todos y prueba | Hecho (compatible con avisos generales y de proceso del módulo `notificaciones`) |
| MRF-14 / MRF-15 push con la app cerrada y abrir la pantalla al tocar | **Hecho:** integración Firebase Cloud Messaging (`firebase_core` + `firebase_messaging`) con registro automático/renovación/baja de token, canal Android `procesos` y navegación al proceso desde `data['enlace']` en primer plano, segundo plano o app cerrada |
| MRF-11 reemplazo facial | Hecho: consentimiento (registrar y revocar), análisis de rostros, una foto por rostro, vista previa y generación |
| MRF-12 videoclip | Hecho: planificar desde un audio (estilo, formato, movimiento, subtítulos del karaoke, ideas del asistente), revisar y aprobar el guion, regenerar y aprobar imágenes |
| MRF-17 asistente | Hecho: pestaña «Asistente» general en el inicio y asistente por proyecto con historial, eliminar conversaciones y texto para publicar |

## Push con Firebase (FCM — configurado)

El proyecto Firebase `tiluchirecords-9f43b` está conectado tanto en el backend (`FCM_CREDENCIALES_JSON` en `backend/.env`, fuera de Git) como en esta app (`android/app/google-services.json`, excluido en `.gitignore`):

1. En `android/settings.gradle.kts` y `android/app/build.gradle.kts` el plugin `com.google.gms.google-services` se aplica automáticamente si existe `android/app/google-services.json` (si se clona en otro equipo sin ese archivo, la app sigue compilando en modo bandeja local).
2. Al iniciar sesión y conceder permisos (Android 13+), `NotificacionesControlador` registra el token con `POST /api/v1/notificaciones/dispositivos` (`canal: "FCM"`), escucha renovaciones y lo da de baja antes de cerrar sesión (`POST /api/v1/notificaciones/dispositivos/baja`).
3. **Nunca subir `google-services.json` ni la cuenta de servicio JSON a Git ni compartirlos por chat.**
