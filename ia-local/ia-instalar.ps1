<#
.SYNOPSIS
    Instala la IA local (una sola vez): Python + PyTorch con CUDA,
    las librerías de cada IA, FaceFusion y los modelos, cada uno en la carpeta de su IA.
.EXAMPLE
    .\ia-instalar.ps1                 # todo (unos 10 GB de descarga)
    .\ia-instalar.ps1 -ConSVD         # además SVD (opcional; requiere HF_TOKEN)
    .\ia-instalar.ps1 -SoloModelos    # vuelve a descargar solo los modelos
#>
param([switch]$ConSVD, [switch]$SoloModelos)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\comun.ps1"

function Paso([string]$Texto) { Write-Host "`n== $Texto ==" -ForegroundColor Cyan }

function Ejecutar {
    # sin bloque param: los argumentos (-m, --index-url...) pasan tal cual al programa
    $programa = $args[0]
    $resto = @($args | Select-Object -Skip 1)
    & $programa @resto
    if ($LASTEXITCODE -ne 0) { throw "Falló: $($args -join ' ')" }
}

function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

function Assert-Programa([string]$Comando, [string]$IdWinget, [string]$Nombre) {
    if (Get-Command $Comando -ErrorAction SilentlyContinue) { Write-Host "  ${Nombre}: ok"; return }
    Write-Host "  $Nombre no está instalado: instalando con winget ..." -ForegroundColor Yellow
    winget install --id $IdWinget -e --accept-package-agreements --accept-source-agreements
    Update-Path
    if (-not (Get-Command $Comando -ErrorAction SilentlyContinue)) {
        throw "Instala $Nombre, cierra y abre la terminal, y vuelve a ejecutar .\ia-instalar.ps1"
    }
}

function Resolve-FFmpeg {
    $ErrorActionPreference = "Continue"
    $cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $candidatos = @("$env:LOCALAPPDATA\Microsoft\WinGet\Links\ffmpeg.exe")
    $candidatos += @(Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter ffmpeg.exe -Recurse -ErrorAction SilentlyContinue |
        ForEach-Object { $_.FullName })
    $candidatos += @("$env:ProgramFiles\FFmpeg\bin\ffmpeg.exe", "C:\ffmpeg\bin\ffmpeg.exe")
    foreach ($c in $candidatos) { if ($c -and (Test-Path $c)) { return $c } }
    return $null
}

function Install-FFmpegEnVenv {
    # FaceFusion necesita ffmpeg.exe y ffprobe.exe: se dejan dentro de .venv\Scripts (sin depender del PATH ni de winget)
    $destino = Join-Path $Raiz ".venv\Scripts"
    if ((Test-Path (Join-Path $destino "ffmpeg.exe")) -and (Test-Path (Join-Path $destino "ffprobe.exe"))) {
        Write-Host "  FFmpeg y ffprobe: ok (.venv)"; return
    }
    # 1) un FFmpeg completo ya instalado en la PC
    $ffmpeg = Resolve-FFmpeg
    if ($ffmpeg) {
        $origen = (Get-Item $ffmpeg).Target
        if (-not $origen) { $origen = $ffmpeg } elseif ($origen -is [array]) { $origen = $origen[0] }
        $carpeta = Split-Path $origen -Parent
        if (Test-Path (Join-Path $carpeta "ffprobe.exe")) {
            Copy-Item (Join-Path $carpeta "ffmpeg.exe"), (Join-Path $carpeta "ffprobe.exe") $destino -Force
            Write-Host "  FFmpeg y ffprobe: ok (copiados desde $carpeta)"; return
        }
    }
    # 2) descargar una compilación oficial para Windows desde GitHub (BtbN/FFmpeg-Builds)
    Write-Host "  Descargando FFmpeg completo (ffmpeg + ffprobe, ~200 MB) ..." -ForegroundColor Cyan
    $url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    $zip = Join-Path $env:TEMP "ffmpeg-ia-local.zip"
    $temporal = Join-Path $env:TEMP "ffmpeg-ia-local"
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $progresoAnterior = $ProgressPreference
    $ProgressPreference = "SilentlyContinue"   # sin barra: en PowerShell 5.1 la barra hace la descarga muy lenta
    try {
        Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
        if (Test-Path $temporal) { Remove-Item $temporal -Recurse -Force }
        Expand-Archive -Path $zip -DestinationPath $temporal -Force
        foreach ($exe in @("ffmpeg.exe", "ffprobe.exe")) {
            $archivo = Get-ChildItem $temporal -Recurse -Filter $exe | Select-Object -First 1
            if (-not $archivo) { throw "El paquete descargado no trae $exe" }
            Copy-Item $archivo.FullName (Join-Path $destino $exe) -Force
        }
        Write-Host "  FFmpeg y ffprobe: ok (descargados)"
    } finally {
        $ProgressPreference = $progresoAnterior
        Remove-Item $zip, $temporal -Recurse -Force -ErrorAction SilentlyContinue
    }
}

function Resolve-Python312 {
    $ErrorActionPreference = "Continue"   # en PowerShell 5.1, stderr redirigido no debe detener el script
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $ver = & py -3.12 --version 2>$null
        if ($LASTEXITCODE -eq 0 -and $ver -match "Python 3\.12") {
            return @{ Exe = "py"; Args = @("-3.12") }
        }
    }
    foreach ($cmd in @("python3.12", "python")) {
        $found = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($found) {
            $ver = & $found.Source --version 2>$null
            if ($LASTEXITCODE -eq 0 -and $ver -match "Python 3\.12") {
                return @{ Exe = $found.Source; Args = @() }
            }
        }
    }
    $localPy = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    if (Test-Path $localPy) {
        return @{ Exe = $localPy; Args = @() }
    }
    return $null
}

if (-not $SoloModelos) {
    Paso "1/5 Programas necesarios"
    $py312 = Resolve-Python312
    if (-not $py312) {
        Write-Host "  Python 3.12 no está instalado: instalando con winget ..." -ForegroundColor Yellow
        winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
        Update-Path
        $py312 = Resolve-Python312
        if (-not $py312) {
            throw "Instala Python 3.12, cierra y abre la terminal, y vuelve a ejecutar .\ia-instalar.ps1"
        }
    }
    Write-Host "  Python 3.12: ok ($($py312.Exe))"
    Assert-Programa "git" "Git.Git" "Git"

    Paso "2/5 Entorno de Python (.venv)"
    if (-not (Test-Path $PythonVenv)) {
        $venvArgs = @($py312.Args) + @("-m", "venv", (Join-Path $Raiz ".venv"))
        Ejecutar $py312.Exe @venvArgs
    }
    Ejecutar $PythonVenv -m pip install --upgrade pip

    Paso "3/5 PyTorch con CUDA (RTX 3050 Ti)"
    Ejecutar $PythonVenv -m pip install torch==2.9.1 torchvision==0.24.1 torchaudio==2.9.1 --index-url https://download.pytorch.org/whl/cu128

    Paso "4/5 Librerías de las IAs"
    Ejecutar $PythonVenv -m pip install -r (Join-Path $Raiz "servidor\requirements.txt")
    Install-FFmpegEnVenv

    Paso "5/5 FaceFusion 3.9.1"
    $carpetaFF = Join-Path $Raiz "facefusion"
    if (-not (Test-Path (Join-Path $carpetaFF "facefusion.py"))) {
        if ((Test-Path $carpetaFF) -and -not (Get-ChildItem $carpetaFF -Force)) { Remove-Item $carpetaFF }
        Ejecutar git clone https://github.com/facefusion/facefusion.git $carpetaFF
        Ejecutar git -C $carpetaFF checkout $CommitFaceFusion
    }
    # install.py usa el pip que encuentre primero en PATH: debe ser el de .venv
    $env:Path = (Join-Path $Raiz ".venv\Scripts") + ";" + $env:Path
    Push-Location $carpetaFF
    try { Ejecutar $PythonVenv install.py cuda@12 --skip-conda } finally { Pop-Location }

    # audio-separator y faster-whisper pueden instalar onnxruntime (CPU), que tapa a onnxruntime-gpu.
    # Dejar un solo runtime CUDA garantiza GPU tanto en FaceFusion como en RoFormer.
    Write-Host "  Asegurando onnxruntime-gpu único (sin colisión con onnxruntime CPU) ..." -ForegroundColor Cyan
    try { & $PythonVenv -m pip uninstall -y onnxruntime *> $null } catch { }
    Ejecutar $PythonVenv -m pip install --force-reinstall --no-deps onnxruntime-gpu==1.24.4
}

Paso "Modelos (cada uno en la carpeta de su IA)"
$ias = @("roformer", "demucs", "whisper", "facefusion", "stable_diffusion")
if ($ConSVD) { $ias += "svd" }
Push-Location $Raiz
try { Ejecutar $PythonVenv -m servidor.descargar @ias } finally { Pop-Location }

Write-Host "`nIA local instalada." -ForegroundColor Green
Write-Host "  Encender:  .\ia-encender.ps1"
Write-Host "  Probar:    $UrlServidor/docs  (en el navegador, con la IA encendida)"
