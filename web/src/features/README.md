# features/

Una carpeta por módulo del backend (arquitectura que grita). Plantilla:

```
features/<feature>/
├── index.ts      ÚNICA puerta: rutas y lo que otras features pueden usar
├── api/          hooks de TanStack Query sobre shared/api/cliente (claves de caché aquí)
├── model/        lógica pura (estados, «qué falta para habilitar un botón») + pruebas
├── components/   piezas de interfaz de la feature
└── pages/        pantallas: combinan api + model + components; nunca llaman a fetch
```

| Feature            | Módulo del backend      | Fase |
| ------------------ | ----------------------- | ---- |
| `cuentas`          | `cuentas_acceso`        | 1    |
| `proyectos`        | `proyectos_estudio`     | 2    |
| `archivos`         | `activos_multimedia`    | 2    |
| `procesos`         | `orquestacion_procesos` | 3    |
| `karaoke`          | `estudio_karaoke`       | 4    |
| `reemplazo-facial` | `reemplazo_facial`      | 5    |
| `videoclip`        | `produccion_videoclip`  | 6    |
| `asistente`        | `asistente_creativo`    | 7    |
| `administracion`   | `administracion`        | 7    |
| `ayuda`            | — (tutorial y ayuda)    | 8    |
| `notificaciones`   | `notificaciones`        | 9    |
