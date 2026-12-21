# TiluchiRecords — Estudio Creativo Musical con IA

**Universidad Autónoma Gabriel René Moreno (UAGRM)**  
**Materia:** Ingeniería de Software I · Gestión 2-2026 · Mesa Examinadora  

Plataforma multiplataforma (**Web + App Móvil Android**) para producción musical y audiovisual asistida por inteligencia artificial: separación de pistas y generación de karaoke con revisión humana, reemplazo facial con consentimiento auditable, producción guiada de videoclips, asistente creativo contextual (**Tiluchi**) y notificaciones push en tiempo real.

---

## Arquitectura del Repositorio

El proyecto sigue **Screaming Architecture**, **Vertical Slicing**, **Clean Architecture** y **principios SOLID**, con guardas automáticas de arquitectura en cada capa:

```text
Proyecto_Principal/
├── backend/       # API REST + SSE + Worker de procesos (FastAPI, SQLAlchemy 2, Alembic, Python 3.12)
├── web/           # SPA Web (React 19, TypeScript, Vite 8, Tailwind CSS 4, OpenAPI tipado, Web Push)
├── app_movil/     # App Android (Flutter 3.47, Dart 3, Clean Architecture, Firebase FCM)
├── ia-local/      # Microservicio HTTP agnóstico de inferencia GPU (:8100) + Ollama (:11434)
└── verificar-todo.ps1   # Script maestro de verificación de todo el repositorio
```

```mermaid
flowchart LR
    WEB["Web SPA (React 19)\nWeb Push VAPID"] --> API["Backend FastAPI (/api/v1)\n10 módulos · Clean + Vertical Slicing"]
    MOV["App Android (Flutter)\nFirebase FCM"] --> API
    API --> DB[("PostgreSQL / SQLite\n+ Cola Transaccional")]
    API --> ST["Almacenamiento\nS3 / Local HMAC"]
    DB --> WK["Worker Asíncrono\nFlujos OCP + Outbox Push"]
    WK --> IA["ia-local (:8100)\nRoFormer · Demucs · Whisper\nFaceFusion · SD 1.5"]
    WK --> OLL["Ollama (:11434)\nQwen 3 / Gemini respaldo"]
    WK --> PUSH["Web Push (VAPID)\n+ Firebase FCM HTTP v1"]
```

---

## Resumen por Módulo

| Módulo | Stack | Arquitectura y Calidad | Pruebas Automáticas |
| --- | --- | --- | --- |
| [`backend/`](backend/README.md) | FastAPI · SQLAlchemy 2 · Alembic · PyJWT · `pywebpush` · `google-auth` | 10 módulos de negocio, `domain/` Python puro, 66 rutas / 78 operaciones OpenAPI, 4 migraciones Alembic | **84 pruebas** + `ruff` + **4/4 contratos `import-linter`** |
| [`web/`](web/README.md) | React 19 · TypeScript · Vite 8 · Tailwind 4 · TanStack Query · `openapi-fetch` | 11 features autocontenidas, sistema de diseño sin `window.confirm`, burbuja flotante Tiluchi, `/sw.js` Web Push | **47 pruebas Vitest** (9 guardas) + contrato `76/78` + `eslint` + **3/3 Playwright E2E** |
| [`app_movil/`](app_movil/README.md) | Flutter 3.47 · Dart 3 · Firebase Core/Messaging · Secure Storage | 10 features con 3 capas (`datos/`, `dominio/` puro, `presentacion/`), burbuja Tiluchi, vistas previas, FCM | **51 pruebas Flutter** (7 guardas) + `flutter analyze` + APK compilado |
| [`ia-local/`](ia-local/README.md) | FastAPI · PyTorch CUDA · Ollama · FFmpeg | Servicios HTTP agnósticos por modelo (sin lógica de negocio ni acoplamiento al backend) | **31 pruebas unitarias** de contrato y limpieza |

---

## Verificación Completa (Un Solo Comando)

Desde la raíz del repositorio en PowerShell:

```powershell
.\verificar-todo.ps1
```

Ejecuta en cadena la validación arquitectónica, formato, análisis estático, contratos y pruebas de `backend/`, `web/`, `app_movil/` e `ia-local/`.

---

## Arranque Rápido por Módulo

> **Seguridad:** Ningún secreto se incluye en el repositorio. Copia los archivos `.env.example` y configura tus claves locales (`JWT_SECRET`, `VAPID_*`, ruta a credenciales de Firebase Admin SDK y `app_movil/android/app/google-services.json`).

1. **Backend (`:8000`):**
   ```powershell
   cd backend
   copy .env.example .env
   .\.venv\Scripts\python -m alembic upgrade head
   .\.venv\Scripts\python -m uvicorn tiluchi.main:create_app --factory --host 127.0.0.1 --port 8000
   # En otra terminal:
   .\.venv\Scripts\python -m tiluchi.worker
   ```
2. **Web (`:5173`):**
   ```powershell
   cd web
   npm ci
   npm run dev
   ```
3. **App Móvil (Android):**
   ```powershell
   cd app_movil
   flutter pub get
   flutter run
   ```
4. **IA Local (GPU NVIDIA opcional, `:8100` y `:11434`):**
   ```powershell
   cd ia-local
   .\ia-instalar.ps1   # una sola vez
   .\ia-encender.ps1
   ```
