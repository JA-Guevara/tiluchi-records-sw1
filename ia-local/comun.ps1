# Configuración compartida por los scripts de ia-local.
# Las variables se aplican SOLO a esta terminal: no cambian nada global de Windows.

$Raiz       = $PSScriptRoot
$OllamaExe  = "ollama"

# --- Servicio 1: Ollama (modelos de lenguaje) ---
$UrlOllama  = "http://127.0.0.1:11434"
$ArchivoPid = Join-Path $Raiz "ollama.pid"

$env:OLLAMA_MODELS            = Join-Path $Raiz "ollama"   # los modelos de Ollama viven en esta carpeta
$env:OLLAMA_HOST              = "127.0.0.1:11434"          # solo esta PC; nunca expuesto a la red
$env:OLLAMA_MAX_LOADED_MODELS = "1"                         # un modelo: la GPU se comparte con el servidor de modelos
$env:OLLAMA_NUM_PARALLEL      = "1"                         # una petición a la vez: menos VRAM
$env:OLLAMA_FLASH_ATTENTION   = "1"                         # reduce el uso de memoria
$env:OLLAMA_KV_CACHE_TYPE     = "q8_0"                      # contexto en 8 bits: menos VRAM
$env:OLLAMA_KEEP_ALIVE        = "2m"                        # libera la GPU tras 2 min sin uso
$env:OLLAMA_NO_CLOUD          = "1"                         # estrictamente local

# --- Servicio 2: servidor de modelos (audio, rostros, imagen y video) ---
$PythonVenv     = Join-Path $Raiz ".venv\Scripts\python.exe"
$UrlServidor    = "http://127.0.0.1:8100"
$PidServidor    = Join-Path $Raiz "servidor.pid"
$CommitFaceFusion = "72470819a0373be3388b3929c8f8f311f418fc3c"   # FaceFusion 3.9.1

function Test-Ollama {
    try { Invoke-RestMethod -Uri "$UrlOllama/api/tags" -TimeoutSec 2 | Out-Null; return $true }
    catch { return $false }
}

function Test-Servidor {
    try { Invoke-RestMethod -Uri "$UrlServidor/salud" -TimeoutSec 2 | Out-Null; return $true }
    catch { return $false }
}

function Test-ServidorInstalado { return (Test-Path $PythonVenv) }

function Get-ModelosConfigurados {
    Get-Content (Join-Path $Raiz "modelos.txt") |
        ForEach-Object { $_.Trim() } |
        Where-Object { $_ -and -not $_.StartsWith("#") }
}

function Assert-OllamaInstalado {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        $carpetas = @("$env:LOCALAPPDATA\Programs\Ollama", "$env:ProgramFiles\Ollama")
        foreach ($c in $carpetas) {
            if (Test-Path (Join-Path $c "ollama.exe")) { $env:Path = "$c;$env:Path"; break }
        }
    }
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Write-Host "Ollama no está instalado." -ForegroundColor Red
        Write-Host "Instálalo con:  winget install Ollama.Ollama   (o desde https://ollama.com/download)"
        exit 1
    }
    $script:OllamaExe = (Get-Command ollama).Source
}

function Wait-Url([string]$Url, [int]$Segundos = 20) {
    for ($i = 0; $i -lt ($Segundos * 2); $i++) {
        try { Invoke-RestMethod -Uri $Url -TimeoutSec 2 | Out-Null; return $true } catch { }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Wait-Ollama([int]$Segundos = 20) { return (Wait-Url "$UrlOllama/api/tags" $Segundos) }
