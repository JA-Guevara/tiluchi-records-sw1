# TiluchiRecords Web

Frontend React de TiluchiRecords, migrado a FastAPI y organizado por módulos de negocio. El contrato de la API vive en `openapi/openapi.json`; `src/shared/api/esquema.d.ts` se genera desde él.

## Arranque

Requisitos: Node >=22.22, el backend FastAPI y su worker disponibles.

```powershell
npm ci
npm run dev
```

Vite sirve la web en `http://localhost:5173` y redirige `/api` al backend en `http://127.0.0.1:8000`. Para cambiar el servidor, copiar `.env.example` a `.env` y ajustar `BACKEND_URL`. No guardar claves de Gemini ni JWT en la web. La página pública está en `/bienvenida`.

## Verificación

```powershell
npx playwright install chromium
.\verificar-todo.ps1
```

El script valida las reglas, regenera los tipos, formatea, comprueba lint, ejecuta Vitest, compila y ejecuta Playwright. Por defecto Playwright hace las comprobaciones que no necesitan crear datos de prueba. Para los recorridos con registro y proyecto, activar `TILUCHI_WEB_E2E=1` solamente contra un backend de pruebas. Los flujos con GPU requieren su propia validación con archivos autorizados y el worker activo.

Para actualizar el contrato con un backend encendido:

```powershell
npm run api
node scripts/verificar-contrato.mjs
```

## Organización

```
public/
  sw.js                      Service Worker para Web Push
src/
  app/                       composición de rutas, proveedores y marcos
  shared/
    api/                     cliente, sesión, errores, transferencias, SSE
    ui/                      componentes técnicos reutilizables
    lib/                     utilidades puras
  features/
    cuentas/ proyectos/ archivos/ procesos/ notificaciones/ karaoke/
    reemplazo-facial/ videoclip/ asistente/ administracion/ ayuda/
```

Cada feature tiene una puerta pública `index.ts`, consultas en `api/` (cuando consume el backend), pantallas en `pages/`, componentes en `components/`, y lógica pura en `model/` cuando corresponde.

## Producción

`Dockerfile` construye los archivos estáticos y los sirve con Nginx. `nginx.conf` espera un servicio llamado `backend` en el puerto 8000; si el despliegue usa otro DNS, ajustarlo. No publica secretos de la API, y mantiene streaming SSE sin buffering. Configurar `STORAGE_PUBLIC_BASE_URL` en el backend para la URL pública de `/api/v1`, y desplegar con HTTPS y cookies seguras. El worker y la persistencia siguen siendo servicios del backend.
