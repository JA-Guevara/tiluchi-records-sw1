# Backend FastAPI — TiluchiRecords (Mesa Examinadora)

Backend en **Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic** estructurado con **Screaming Architecture, Vertical Slicing, Clean Architecture y SOLID**.

## Puesta en marcha local

```powershell
# 1. Abrir el .env local preparado (no sobrescribir el secreto JWT generado).
# Si falta, copiar .env.example y generar un JWT_SECRET aleatorio de al menos 32 caracteres.
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env

# 2. Aplicar migraciones Alembic
.\.venv\Scripts\alembic.exe upgrade head

# 3. Levantar API REST (/api/v1 y /docs)
.\.venv\Scripts\uvicorn.exe tiluchi.main:create_app --factory --host 127.0.0.1 --port 8000 --reload

# 4. En otra terminal, levantar el worker de procesos largos (cola en BD)
.\.venv\Scripts\python.exe -m tiluchi.worker
```

## Módulos de negocio (`src/tiluchi/`)

1. `cuentas_acceso` — Registro, login con bloqueo anti-fuerza bruta, refresh token rotativo en cookie `httpOnly`, cierre de sesión actual/global, recuperación por correo, perfil, cambio de contraseña y eliminación permanente de cuenta (`RF-01`–`RF-10`).
2. `proyectos_estudio` — CRUD, búsqueda/filtro/orden, portada, duplicación por referencia y resumen agregado del panel sin N+1 (`RF-11`–`RF-15`).
3. `activos_multimedia` — URL prefirmadas (local HMAC o S3), confirmación validada (existencia, MIME, tamaño, duración), vista inline, recorte audio/video, bloqueo si está en uso y limpieza de huérfanos (`RF-16`–`RF-23`).
4. `orquestacion_procesos` — Máquina de estados (`PENDING`, `PROCESSING`, `WAITING_USER`, `COMPLETED`, `FAILED`, `CANCELLED`), etapas, cola atómica Postgres `SKIP LOCKED` (1 GPU a la vez), recuperación de abandonados, SSE en tiempo real, cancelar, reintentar y aprobar (`RF-57`–`RF-64`).
5. `estudio_karaoke` — Separación RoFormer/Demucs con respaldo automático, transcripción + alineación manual + traducción, pausa `WAITING_USER` para revisar letra, subtítulos `.ass`/`.lrc`/`.srt` personalizables, voz guía y mezcla vocal con compensación de desfase (`RF-24`–`RF-35`).
6. `reemplazo_facial` — Consentimientos auditables y revocación con purga de fotos/miniaturas/resultados, análisis de rostros, vista previa de fotograma, reemplazo multi-rostro (calidad alta/rápida), filtro NSFW y marca visible/metadatos `"Generado con IA"` (`RF-36`–`RF-45`).
7. `produccion_videoclip` — Análisis de audio, guion con Ollama validado por backend, pausas `WAITING_USER` para editar guion y regenerar escenas individuales, formatos `16:9`/`9:16`/`1:1`, movimiento `zoom`/`paneo`/`svd`, imágenes propias y subtítulos opcionales (`RF-46`–`RF-56`).
8. `asistente_creativo` — Chat síncrono y streaming SSE con protección de GPU (respaldo automático a Gemini o guía local), historial por proyecto, propuestas de guion y metadatos de publicación (`RF-65`–`RF-68`).
9. `administracion` — Gestión/bloqueo de usuarios, monitoreo de IA local + cola + procesos globales, límites configurables por usuario y bitácora de auditoría (`RF-71`–`RF-74`).
10. `notificaciones` — Bandeja de avisos (proceso terminado, fallido, en revisión, cancelado, consentimiento revocado, cuenta bloqueada), dispositivos push, preferencias por tipo y envío con reintentos: Web Push (VAPID) para la web y FCM para Android (`RF-64`, `NRF-01`–`NRF-09`).

### Notificaciones push

```powershell
# Una sola vez: genera las claves VAPID y las escribe en .env sin mostrarlas
.\.venv\Scripts\python -m tiluchi.notificaciones.infrastructure.generar_claves_vapid
```

- `FCM_CREDENCIALES_JSON` es la **ruta** al JSON de la cuenta de servicio de Firebase, guardado fuera del proyecto.
- `GET /salud` muestra qué canales están activos (`"push": {"WEB_PUSH": true, "FCM": true}`).
- El worker envía los avisos en un hilo aparte cada 2 s, aunque la GPU esté ocupada.

## Verificación de calidad y arquitectura

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src tests
.\.venv\Scripts\lint-imports.exe
```


## Compatibilidad multimedia y verificaciones de migracion

- `FFMPEG_PATH` y `FFPROBE_PATH` admiten rutas absolutas a los ejecutables. Sin configuracion, se busca en `PATH` y despues en el entorno hermano `ia-local/.venv` (`Scripts` en Windows o `bin` en Linux).
- Instalar con `python -m pip install -r requirements.txt`; incluye `librosa` y `soundfile`. RF-46 decodifica WAV/MP3 y otros formatos con FFmpeg, mide duracion/energia y declara `metodo` y `secciones_estimadas`. Un respaldo no debe atribuir BPM ficticio a audio invalido.
- RF-20: FFprobe mide la duracion real al confirmar audio/video; la duracion declarada es solo orientativa.
- RF-45: ia-local responde HTTP 422 con `detail.codigo=contenido_rechazado` cuando su analizador rechaza contenido. El backend lo traduce a `CONTENT_POLICY_VIOLATION`.
- RF-64: el módulo dedicado `notificaciones` expone `/api/v1/notificaciones` (bandeja, leer, leer-todas, preferencias, dispositivos push y aviso de prueba) respaldado por `notifications`, `push_devices`, `notification_preferences` y `push_deliveries` (la tabla heredada `job_notifications` fue eliminada en la migración `9e4b2a1c7f10`). Aplicar `alembic upgrade head` antes de iniciar en producción.
- Administración inicial: usar `.\.venv\Scripts\python.exe scripts/crear_admin.py --correo ... --nombre ... --password ...` para crear o promover una cuenta `ADMIN`.
- RNF-01/02: reclamacion de cola serializada en PostgreSQL antes de `SKIP LOCKED`, heartbeat y recuperacion periodica de procesos abandonados.

### Pruebas de integracion reales (sin modelos falsos para multimedia)

```powershell
python -m pytest -m ffmpeg -v
# Con una base PostgreSQL VACIA y dedicada cuyo nombre termine en _test:
$env:TILUCHI_TEST_POSTGRES_URL = 'postgresql+psycopg://usuario:clave@localhost:5432/tiluchi_test'
python -m pytest -m postgres -v
# Con ia-local y Ollama encendidos:
$env:TILUCHI_TEST_IA = '1'
python -m pytest -m ia_local -v
# Opcional: inferencia Demucs/Ollama, con modelos ya descargados y GPU disponible:
$env:TILUCHI_TEST_IA_INFERENCIA = '1'
python -m pytest -m ia_local -v
```

Los tests externos son optativos; no representar un resultado omitido como exito. `POST /api/v1/proyectos/{id}/procesos` es un endpoint avanzado que conserva la validacion del flujo registrado.

### Verificacion ejecutada el 20-12-2026 (actualizada)

- 55 pruebas aprobadas, incluidas las HTTP de punta a punta, las de FFmpeg/FFprobe reales y la de **PostgreSQL real en la VM de AWS** (migraciones, concurrencia de la cola y recuperación de procesos). 2 omitidas: requieren la IA local encendida.
- Ruff sin incidencias · Import-linter 4/4 contratos · `ia-local`: 27 pruebas aprobadas.
- Falta: pruebas con la IA local encendida (`TILUCHI_TEST_IA=1`) y flujos reales de karaoke, reemplazo facial y videoclip.

### Revalidación de la suite ampliada (20-12-2026)

- Suite backend: **55 aprobadas y 9 externas omitidas** en la ejecución local (SQLite, adaptadores falsos y FFmpeg/FFprobe reales). Se corrigió el manejo de errores de inicialización del transporte HTTP para que `/salud` no falle si falta la dependencia del proxy.
- Servidor `ia-local`: **27 pruebas aprobadas** con falsos; Ruff limpio e import-linter 4/4 contratos.
- Al habilitar las pruebas de conectividad de ia-local, Ollama, Gemini y PostgreSQL, las cuatro no pudieron conectarse desde la sesión de validación. Esto no invalida la verificación previa de PostgreSQL, pero no constituye una nueva verificación real. No se ejecutaron inferencias GPU.

### Verificación completa en la PC

`.\verificar-todo.ps1` revisa en un paso las dependencias del `.venv`, las pruebas, ruff e import-linter, la IA local (Ollama y servidor de modelos) y, si está encendida, las pruebas de contrato e inferencia real. Al final muestra qué IA usa el backend.

### Configuración local del entorno

El archivo `backend/.env` no debe subirse a Git. Está ordenado en 6 secciones, como en el diagramador: aplicación, base de datos, almacenamiento, IA, Redis (reservado) y pruebas. Solo contiene lo esencial; el resto tiene valores por defecto en `src/tiluchi/config/settings.py`.

- `DATABASE_URL`: PostgreSQL en la VM de AWS (base `tiluchi`, solo SSL). Sin internet, usar `sqlite:///./tiluchi_dev.db`.
- `IA_PROVEEDOR`: `auto` (Ollama y luego Gemini), `gemini` o `reglas`.
- `AI_API_KEY`: clave de Gemini, solo si se desea usar el respaldo en la nube; `AI_MODEL` debe corresponder a un modelo habilitado en esa cuenta. Ollama y el servidor de modelos locales no requieren esa clave.
- `TILUCHI_TEST_POSTGRES_URL`: URL de una base **vacía, dedicada a pruebas y terminada en `_test`**. Nunca la base real: la prueba aplica y revierte migraciones.
- `TILUCHI_TEST_IA=1`: habilita la prueba de conectividad con IA local. `TILUCHI_TEST_OLLAMA=1` habilita Ollama independientemente; `TILUCHI_TEST_GEMINI=1` habilita Gemini.
- `TILUCHI_TEST_IA_INFERENCIA=1`: habilita la prueba de inferencia cuando los modelos estén descargados.

Las variables del proceso tienen prioridad sobre `.env`. Alembic usa `DATABASE_URL` de `.env` si no existe una sobrescritura en el proceso. Las pruebas externas leen solamente las opciones `TILUCHI_TEST_*` del archivo. Ejecutar desde `backend/`:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m pytest -m postgres -v   # usa la base tiluchi_test de la VM
.\.venv\Scripts\python.exe -m pytest -m ia_local -v
```

Si el Python original no está instalado, primero recrear el entorno virtual con una instalación válida de Python 3.12 y reinstalar `requirements.txt`. No compartir el contenido del `.env` ni sus claves.


### Verificación completa con IA real

Desde `backend/`, con la IA local encendida y la BD de pruebas `tiluchi_test` vacía:

```powershell
# Probar todos los módulos y usar Gemini para las pruebas de lenguaje (sin exigir Ollama):
.\.venv\Scripts\python.exe scripts/verificar.py --reales --gemini
# Solo dependencias externas (más rápido para diagnosticar):
.\.venv\Scripts\python.exe scripts/verificar.py --reales --gemini --solo-externas
# Opcional: verificar también Ollama y proporcionar material autorizado para FaceFusion:
.\.venv\Scripts\python.exe scripts/verificar.py --reales --gemini --ollama --video "D:\pruebas\video.mp4" --foto "D:\pruebas\foto.jpg"
```

El ejecutor usa el `.env` actual sin modificarlo. Si falta `TILUCHI_TEST_POSTGRES_URL`, solo deriva `tiluchi_test` cuando `DATABASE_URL` apunta a la base `tiluchi`. Rechaza la base de la aplicación y el test verifica que no existan tablas ni migraciones activas. Las pruebas Gemini exigen que realmente responda Gemini, sin aceptar el respaldo de Ollama o determinista. Demucs, RoFormer, Whisper, Stable Diffusion y FaceFusion requieren los modelos locales. Con SVD deshabilitado, se prueba el montaje real mediante FFmpeg. Sin foto/video autorizados, FaceFusion real se omite; las demás pruebas no dependen de ellos. Para comprobar que Whisper reconoce voz (no solo el contrato de silencio), proporcionar `--audio` con un fragmento corto y autorizado que contenga voz en español.

### Validación real adicional — 20-12-2026

Se reejecutó la suite completa (55 aprobadas, 8 conexiones/inferencias por HTTP fallidas y 1 caso facial omitido por falta inicial de material autorizado de prueba). No se modificó `.env` ni se usó la base de aplicación. Al no estar disponibles los puertos/servicios de red desde la sesión, se verificaron los motores instalados directamente y después los tres flujos reales con `TestClient`, transporte ASGI interno, SQLite aislada y archivos sintéticos. Resultados:

| Flujo real | Resultado |
| --- | --- |
| Karaoke: carga, medición, RoFormer, Whisper, revisión, FFmpeg, exportación LRC | COMPLETED (18,7 s del flujo creativo) |
| Facial: bloqueo previo, consentimiento, detección, HyperSwap, marca y revocación | COMPLETED (55,1 s) |
| Videoclip: análisis audio, guion por reglas, revisión, SD, aprobación y montaje | COMPLETED (29,2 s) |

También se probó Demucs real. La variante de inferencia SVD no está instalada; se validó su respuesta 503 y el respaldo FFmpeg habilitado. El servidor `ia-local` quedó con 31 pruebas aprobadas tras corregir FFmpeg, selección de pesos locales y codificación del proceso nativo. Backend: Ruff limpio, 4/4 contratos import-linter. La prueba combinada usó `librosa` disponible en el entorno de IA; el entorno virtual independiente del backend no tiene todavía ese paquete instalado y emplea el respaldo NumPy identificado. Debe completarse la instalación de `requirements.txt` en ese entorno para utilizarlo independientemente.

Pendiente de corroboración por red en esta sesión: PostgreSQL AWS, Gemini, Ollama y comunicación por puertos entre procesos independientes. Las pruebas con modelos reales en proceso no certifican estas conexiones ni representan pruebas de carga con canciones completas.

### Verificación estricta desde PowerShell (actualizada 20-12-2026)

Con IA local encendida, ejecutar `./verificar-todo.ps1`. Ahora realiza las 57 pruebas locales y las 9 pruebas externas, sin considerar omitidas como aprobadas. Activa chat Ollama, Gemini, PostgreSQL aislado y las inferencias locales. El material de voz y rostros sintéticos se encuentra en `tests/fixtures/ia_real/`; los archivos propios opcionales deben ser autorizados. Para voz propia, `TILUCHI_TEST_IDIOMA` permite indicar el idioma (por defecto `es`). Para la muestra sintética se verifica el texto en inglés. PostgreSQL sigue exigiendo una BD vacía terminada en `_test`; nunca migra la BD de aplicación. El diagnóstico `/salud` también utiliza SQLite y almacenamiento temporal.

La ejecución compartida desde la terminal del usuario confirmó 57 pruebas locales y 5 externas aprobadas, los dos servicios activos, `librosa 0.11.0` instalado y 4/4 contratos. Quedaron cuatro pruebas externas omitidas en la ejecución previa: Ollama chat, Gemini, PostgreSQL y FaceFusion. El nuevo script las activa automáticamente. La ejecución estricta local se comprobó nuevamente (57 aprobadas, 9 externas excluidas por selección). También se comprobó que devuelve error cuando hay pruebas omitidas. El origen de la prueba con servicios reales debe mantener acceso a los proveedores; no se debe desactivar el control de red del entorno.

Para validar únicamente la suite local: `./verificar-todo.ps1 -SoloLocales`.
