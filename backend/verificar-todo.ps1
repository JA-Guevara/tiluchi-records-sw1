# Verificación completa y estricta del backend de TiluchiRecords.
# Uso: .\verificar-todo.ps1 (IA local encendida). Para validar solo lo local: -SoloLocales
param([switch]$SoloLocales)

$ErrorActionPreference = "Continue"
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$resultados = @()

function Paso([string]$titulo) { Write-Host ""; Write-Host "== $titulo" -ForegroundColor Cyan }
function Anotar([string]$nombre, [bool]$ok, [string]$detalle) {
    $script:resultados += [pscustomobject]@{ Verificacion = $nombre; Estado = $(if ($ok) { "OK" } else { "FALLA" }); Detalle = $detalle }
}

if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "No existe .venv. Crea el entorno: python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt" -ForegroundColor Red
    exit 1
}

Paso "1/5 Dependencias del entorno virtual"
& $python -c "import fastapi, sqlalchemy, psycopg, librosa, soundfile, numba, bcrypt; print('librosa', librosa.__version__, '| bcrypt', bcrypt.__version__)"
Anotar "Dependencias (.venv)" ($LASTEXITCODE -eq 0) "requirements.txt"

Paso "2/5 Pruebas automáticas locales (sin conexión a servicios reales)"
& $python scripts/verificar.py --solo-locales --exigir-todas
Anotar "Pruebas automáticas locales" ($LASTEXITCODE -eq 0) "sin omisiones"

Paso "3/5 Reglas de arquitectura y estilo"
& $python -m ruff check src tests scripts
$okRuff = ($LASTEXITCODE -eq 0)
& (Join-Path $PSScriptRoot ".venv\Scripts\lint-imports.exe")
Anotar "Ruff + import-linter" ($okRuff -and $LASTEXITCODE -eq 0) "4 contratos"

if ($SoloLocales) {
    Write-Host ""
    $resultados | Format-Table -AutoSize
    if ($resultados.Estado -contains "FALLA") { exit 1 }
    Write-Host "Validación LOCAL aprobada. Servicios reales no comprobados." -ForegroundColor Yellow
    exit 0
}

Paso "4/5 IA local encendida"
$ollama = $false; $modelos = $false
try { $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 5; $ollama = $true; Write-Host ("Ollama: " + (($tags.models | ForEach-Object { $_.name }) -join ", ")) } catch { Write-Host "Ollama no accesible" -ForegroundColor Yellow }
try { $s = Invoke-RestMethod -Uri "http://127.0.0.1:8100/salud" -TimeoutSec 5; $modelos = ($s.estado -eq "ok"); Write-Host ("Servidor de modelos: " + $s.estado + " | GPU: " + $s.gpu) } catch { Write-Host "Servidor de modelos no accesible" -ForegroundColor Yellow }
Anotar "Ollama (:11434)" $ollama "ia-encender.ps1"
Anotar "Servidor de modelos (:8100)" $modelos "ia-encender.ps1"

Paso "5/5 Contratos e inferencias reales (Ollama, Gemini, PostgreSQL y modelos locales)"
# Usar exclusivamente una base de prueba aislada. Los archivos faciales y de voz son sintéticos.
# Se ejecutan también Gemini y PostgreSQL aunque Ollama o el servidor de modelos estén apagados.
& $python scripts/verificar.py --reales --gemini --ollama --solo-externas --exigir-todas
Anotar "Contratos e inferencia con IA real" ($LASTEXITCODE -eq 0) "9 pruebas sin omisiones"

# Salud del backend con los proveedores configurados en .env, pero con BD y almacenamiento aislados.
$salud = @"
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path.cwd() / "src"))
from fastapi.testclient import TestClient
from tiluchi.config.settings import Settings
from tiluchi.main import create_app
with TemporaryDirectory(prefix="tiluchi_salud_prueba_") as temporal:
    cfg = Settings(APP_ENV="test", DATABASE_URL="sqlite:///:memory:", STORAGE_BACKEND="local", STORAGE_LOCAL_DIR=temporal)
    app = create_app(cfg, crear_tablas=True)
    respuesta = TestClient(app).get("/salud")
    respuesta.raise_for_status()
    datos = respuesta.json()
    ia = datos["ia"]
    print("IA activa en el backend:", ia["proveedor_activo"], "| servidor de modelos:", ia["servidor_modelos_disponible"])
    assert datos["estado"] == "ok" and ia["servidor_modelos_disponible"]
    app.state.contenedor.engine.dispose()
"@
$salud | & $python -
Anotar "/salud del backend" ($LASTEXITCODE -eq 0) "BD SQLite aislada"

Write-Host ""
$resultados | Format-Table -AutoSize
if ($resultados.Estado -contains "FALLA") {
    Write-Host "Verificación INCOMPLETA. Revisar las pruebas fallidas u omitidas." -ForegroundColor Red
    exit 1
}
Write-Host "Todo verificado: pruebas locales y servicios reales, sin omisiones." -ForegroundColor Green
exit 0
