# IA local

Modelos de IA que corren en esta PC, expuestos como **servicios HTTP**. Igual que Ollama, estos servicios
**no saben quién los consume ni para qué**: reciben archivos y parámetros técnicos, ejecutan el modelo y
devuelven el resultado. Toda decisión (qué modelo usar, qué hacer si falla, cómo combinar resultados)
le corresponde a la aplicación cliente.

| Servicio | URL | Modelos |
|---|---|---|
| **Ollama** | `http://127.0.0.1:11434` | Modelos de lenguaje (texto e imágenes) |
| **Servidor de modelos** | `http://127.0.0.1:8100` | Audio, rostros, imagen y video (lo que Ollama no ejecuta) |

## Estructura (una carpeta por IA)

```
ia-local/
├── README.md
├── ia-instalar.ps1     Instala todo una sola vez (Python + CUDA, librerías, FaceFusion y modelos)
├── ia-encender.ps1     Enciende Ollama (:11434) y el servidor de modelos (:8100)
├── ia-apagar.ps1       Apaga ambos y libera la GPU
├── comun.ps1           Configuración compartida (no se ejecuta solo)
├── modelos.txt         Modelos de Ollama
│
├── ollama/             Qwen 3.5 (2B) · Qwen 3 (4B)
├── roformer/           Mel-Band RoFormer
├── demucs/             Demucs
├── whisper/            Whisper large-v3-turbo
├── facefusion/         FaceFusion 3.9.1 (programa + modelos)
├── stable-diffusion/   Stable Diffusion 1.5
├── svd/                Stable Video Diffusion XT (opcional)
│
└── servidor/           Código del servidor de modelos
    ├── app.py          Endpoints
    ├── modelos/        Un archivo por IA
    ├── descargar.py    Descarga cada modelo en su carpeta
    └── pruebas/        Pruebas automáticas (sin GPU)
```

## IAs locales

| IA | Modelo | Servicio | Endpoint | Carpeta |
|---|---|---|---|---|
| Qwen 3.5 | `qwen3.5:2b` | Ollama | `POST /api/chat` | `ollama/` |
| Qwen 3 | `qwen3:4b` | Ollama | `POST /api/chat` | `ollama/` |
| Mel-Band RoFormer | `vocals_mel_band_roformer` | Servidor de modelos | `POST /audio/separar` (`modelo=roformer`) | `roformer/` |
| Demucs | `htdemucs` | Servidor de modelos | `POST /audio/separar` (`modelo=demucs`) | `demucs/` |
| Whisper | `large-v3-turbo` | Servidor de modelos | `POST /audio/transcribir` | `whisper/` |
| FaceFusion | detector + `hyperswap_1a_256` | Servidor de modelos | `POST /rostros/detectar` · `POST /rostros/reemplazar` | `facefusion/` |
| Stable Diffusion | `1.5` | Servidor de modelos | `POST /imagenes/generar` | `stable-diffusion/` |
| SVD | `img2vid-xt` | Servidor de modelos | `POST /video/animar` | `svd/` (opcional) |

## Contrato del servidor de modelos (:8100)

Documentación interactiva con el servidor encendido: **`http://127.0.0.1:8100/docs`**.

| Endpoint | Entrada | Respuesta |
|---|---|---|
| `GET /salud` | — | `estado`, `gpu`, `ocupado` |
| `GET /modelos` | — | Cada IA con `descargado` y `tamano_gb` |
| `POST /audio/separar` | `archivo`, `modelo` (`roformer` \| `demucs`) | `archivos.voz`, `archivos.instrumental` (URLs) |
| `POST /audio/transcribir` | `archivo`, `idioma` (opcional), `traducir` | `language`, `segments[]` con `start`, `end`, `text`, `words[]` |
| `POST /rostros/detectar` | `video`, `intervalo_segundos`, `max_rostros` | `rostros[]` con `id`, `frame_referencia`, `posicion_rostro`, `segundo`, `apariciones`, `confianza`, `bbox`, `miniatura_url` |
| `POST /rostros/reemplazar` | `video`, `foto`, `frame_referencia`, `posicion_rostro`, `modelo` | `archivo` (URL del video) |
| `POST /imagenes/generar` | JSON: `prompt`, `negative_prompt`, `ancho`, `alto`, `pasos`, `guia`, `semilla` | `archivo` (URL), `semilla` |
| `POST /video/animar` | `imagen`, `cuadros`, `motion_bucket_id`, `fps`, `pasos`, `ancho`, `alto`, `semilla` | `archivo` (URL del MP4) |
| `GET /resultados/{id}/{archivo}` | — | El archivo generado |
| `DELETE /resultados/{id}` | — | Borra los archivos de esa petición |

Reglas del servicio:
- **Sin decisiones propias:** si el modelo pedido falla, responde el error; no cambia a otro modelo por su cuenta.
- **Sin valores ocultos:** no hay prompts ni parámetros fijos; todo llega en la petición (con valores por defecto técnicos).
- **Errores:** `400`/`422` dato inválido · `503` modelo no instalado · `504` límite de tiempo excedido · `500` falla del modelo (con el detalle).
- **Archivos:** los generados se descargan por URL y se borran solos a las 2 horas; los recibidos se borran al terminar.
- Las peticiones de imagen, video y rostros pueden tardar minutos: el cliente debe usar un timeout amplio.

## Instalación (una sola vez)

Requisitos: Windows, GPU NVIDIA con el driver actualizado, ~15 GB libres y Ollama instalado.

```powershell
cd "D:\Uagrm\2 - 2026\Ingenieria de Software I\Mesa Examinadora\Proyecto_Principal\ia-local"
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned   # solo si PowerShell bloquea los scripts
.\ia-instalar.ps1
```

1. Verifica Python 3.12, Git y FFmpeg (los instala con `winget` si faltan).
2. Crea `.venv` e instala PyTorch con CUDA.
3. Instala las librerías de cada IA (`servidor\requirements.txt`).
4. Clona FaceFusion 3.9.1 en `facefusion\` con su runtime para GPU.
5. Descarga cada modelo en la carpeta de su IA (~10 GB).

- SVD es opcional: `.\ia-instalar.ps1 -ConSVD` (pide más de 4 GB de VRAM, un `HF_TOKEN` y aceptar su licencia en Hugging Face).
- Si una descarga se corta: `.\ia-instalar.ps1 -SoloModelos`.
- Modelos de Ollama: `ollama pull qwen3.5:2b` y `ollama pull qwen3:4b` con `.\ia-encender.ps1 -SinPrecarga` abierto.

## Uso

```powershell
.\conectar-gpu-aws.ps1           # Enciende Ollama (:11434) + GPU (:8100) + tunel a AWS con logs en vivo
.\ia-encender.ps1                # Solo local: Ollama + servidor de modelos (Ctrl+C apaga todo)
.\ia-encender.ps1 -SinServidor   # Solo Ollama local
.\ia-apagar.ps1                  # Apaga ambos y libera la GPU desde otra terminal
```

- La primera vez en un equipo nuevo puedes indicar `-HostAws "<IP>"` (se guarda en `.aws-host`, fuera de Git) y `-ClavePem "<ruta>"` (si se omite, la busca en `~/.ssh` o carpetas padre).
- Soporta `-SinPrecarga`, `-SoloTunel` y `-SinLogs` igual que el script del Diagramador.

Para consumirlos en local basta con las dos URLs: `http://127.0.0.1:11434` y `http://127.0.0.1:8100`.

## GPU de 4 GB

1. El servidor de modelos atiende **una petición de GPU a la vez**: carga el modelo al llegar la petición y lo libera al terminar.
2. Antes de usar la GPU pide a Ollama que suelte su modelo (`keep_alive: 0`). Si un cliente llama a Ollama
   mientras corre un modelo pesado, la memoria puede no alcanzar: conviene no hacer ambas cosas a la vez.
3. Ollama carga máximo 1 modelo y lo libera a los 2 minutos sin uso.
4. Solo puede haber un Ollama en el puerto 11434: no encender otro a la vez.

## Configuración

`comun.ps1` (Ollama, solo para la terminal donde se ejecuta):

| Variable | Valor | Motivo |
|---|---|---|
| `OLLAMA_MODELS` | `ia-local\ollama` | Modelos dentro de esta carpeta |
| `OLLAMA_HOST` | `127.0.0.1:11434` | Solo accesible desde esta PC |
| `OLLAMA_MAX_LOADED_MODELS` | `1` | La GPU se comparte con el servidor de modelos |
| `OLLAMA_NUM_PARALLEL` | `1` | Menos VRAM |
| `OLLAMA_FLASH_ATTENTION` / `OLLAMA_KV_CACHE_TYPE` | `1` / `q8_0` | Menos memoria |
| `OLLAMA_KEEP_ALIVE` | `2m` | Libera la GPU pronto |
| `OLLAMA_NO_CLOUD` | `1` | Estrictamente local |

`servidor\config.py`: qué versión de cada modelo se usa (cambiable con variables de entorno, por ejemplo
`WHISPER_DISPOSITIVO=cpu` si falta VRAM).

## Pruebas

```powershell
.\.venv\Scripts\python -m unittest discover -s servidor\pruebas -t .
```

## Problemas comunes

| Síntoma | Causa y solución |
|---|---|
| "Ya hay un Ollama respondiendo" | Hay otro Ollama abierto (por ejemplo, el de la bandeja). Apágalo y vuelve a intentar |
| `503 ... no está instalado` | Falta esa IA: `.\ia-instalar.ps1` (o `-SoloModelos`) |
| `500 ... out of memory` | La GPU se llenó: cierra otras apps con GPU; para Whisper usa `WHISPER_DISPOSITIVO=cpu` |
| Respuestas lentas | Poca RAM libre: cierra navegador, Android Studio y Docker |
| El script no se ejecuta | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |

## Revalidación local con RTX 3050 Ti — 20-12-2026

- Suite: 31 pruebas de contrato, limpieza, selección de caché y regresión de codificación aprobadas.
- Inferencia con pesos descargados: Demucs y RoFormer devolvieron ambas pistas; Whisper transcribió voz sintética usando CUDA; Stable Diffusion generó dos imágenes de 512 × 512; FaceFusion detectó y reemplazó un rostro sintético con HyperSwap, generando un MP4 válido. Se usaron archivos sintéticos de prueba, no datos de usuarios.
- Correcciones: localizar FFmpeg en `.venv/Scripts` incluso al importar la aplicación directamente; resolver el snapshot local de Whisper, Stable Diffusion y SVD sin consultas implícitas al Hub; interpretar la salida del proceso nativo en Windows con sustitución de caracteres inválidos. Los modelos ausentes tienen un error explícito.
- SVD no tiene pesos descargados y devolvió 503 como corresponde; el backend está configurado con `IA_SVD_HABILITADO=false` y emplea animación por FFmpeg.
- Estas inferencias se ejecutaron directamente contra el código ASGI y los modelos instalados sin tráfico externo. No equivalen a demostrar que los puertos locales se encuentran accesibles desde otros procesos.
