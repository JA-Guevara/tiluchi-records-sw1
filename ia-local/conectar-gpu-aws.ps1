<#
.SYNOPSIS
    Todo en una sola terminal: enciende Ollama (:11434), el servidor de modelos GPU (:8100)
    y abre el tunel SSH inverso hacia AWS con reconexion automatica.
    Presiona Ctrl+C para cerrar el tunel y apagar los servicios que este script inicio.
.EXAMPLE
    .\conectar-gpu-aws.ps1 -HostAws "3.137.160.245" -ClavePem "D:\ruta\tu-clave.pem"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$HostAws,

    [Parameter(Mandatory = $true)]
    [string]$ClavePem,

    [string]$Usuario = "ubuntu",
    [switch]$SoloTunel
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
. "$PSScriptRoot\comun.ps1"

if (-not (Test-Path -LiteralPath $ClavePem)) {
    throw "No se encontro la clave SSH en: $ClavePem"
}

$ollamaPropio = $null
$servidorPropio = $null

try {
    if (-not $SoloTunel) {
        # 1. Ollama (:11434)
        if (Test-Ollama) {
            Write-Host "[OK] Ollama (:11434) ya estaba encendido; se reutiliza." -ForegroundColor Green
        } else {
            Assert-OllamaInstalado
            New-Item -ItemType Directory -Force -Path $env:OLLAMA_MODELS | Out-Null
            Write-Host "[1/3] Encendiendo Ollama (:11434)..." -ForegroundColor Cyan
            $ollamaPropio = Start-Process -FilePath $OllamaExe -ArgumentList "serve" -WindowStyle Hidden -PassThru
            Set-Content -Path $ArchivoPid -Value $ollamaPropio.Id
            if (-not (Wait-Ollama 25)) {
                throw "Ollama no respondio en 25 s."
            }
            Write-Host "[OK] Ollama listo en $UrlOllama" -ForegroundColor Green
        }

        # 2. Servidor de modelos GPU (:8100)
        if (Test-Servidor) {
            Write-Host "[OK] Servidor de modelos (:8100) ya estaba encendido; se reutiliza." -ForegroundColor Green
        } else {
            if (-not (Test-ServidorInstalado)) {
                throw "Servidor de modelos no instalado. Ejecuta primero .\ia-instalar.ps1"
            }
            Write-Host "[2/3] Encendiendo servidor de modelos GPU (:8100)..." -ForegroundColor Cyan
            $logOut = Join-Path $Raiz "servidor_tunel.out.log"
            $logErr = Join-Path $Raiz "servidor_tunel.err.log"
            $servidorPropio = Start-Process -FilePath $PythonVenv `
                -ArgumentList "-m", "servidor" `
                -WorkingDirectory $Raiz `
                -WindowStyle Hidden `
                -RedirectStandardOutput $logOut `
                -RedirectStandardError $logErr `
                -PassThru
            Set-Content -Path $PidServidor -Value $servidorPropio.Id
            if (-not (Wait-Url "$UrlServidor/salud" 60)) {
                Write-Host "Ultimas lineas del error de :8100:" -ForegroundColor Red
                if (Test-Path $logErr) { Get-Content $logErr -Tail 25 }
                throw "El servidor de modelos (:8100) no respondio en 60 s."
            }
            $saludLocal = Invoke-RestMethod -Uri "$UrlServidor/salud" -TimeoutSec 3
            Write-Host ("[OK] Servidor de modelos listo en $UrlServidor (GPU: " + $saludLocal.gpu + ")") -ForegroundColor Green
        }
    }

    Write-Host "`n============================================================" -ForegroundColor Green
    Write-Host "  [3/3] TUNEL GPU ACTIVO -> $Usuario@$HostAws" -ForegroundColor Green
    Write-Host "  Puertos expuestos a AWS: :8100 (modelos GPU) y :11434 (Ollama)" -ForegroundColor Green
    Write-Host "  Verifica en vivo: https://tiluchi-3-137-160-245.sslip.io/salud" -ForegroundColor Green
    Write-Host "  Presiona Ctrl+C para cerrar el tunel y liberar la GPU." -ForegroundColor Green
    Write-Host "============================================================`n" -ForegroundColor Green

    while ($true) {
        & ssh -N `
            -o ServerAliveInterval=30 `
            -o ServerAliveCountMax=3 `
            -o ExitOnForwardFailure=yes `
            -o StrictHostKeyChecking=accept-new `
            -R 8100:127.0.0.1:8100 `
            -R 11434:127.0.0.1:11434 `
            -i $ClavePem `
            "$Usuario@$HostAws"
        Write-Host "Tunel interrumpido (codigo $LASTEXITCODE). Reintentando en 5 segundos..." -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    }
} finally {
    if ($servidorPropio -and -not $servidorPropio.HasExited) {
        & taskkill /PID $servidorPropio.Id /T /F *> $null
        Remove-Item $PidServidor -ErrorAction SilentlyContinue
    }
    if ($ollamaPropio -and -not $ollamaPropio.HasExited) {
        & taskkill /PID $ollamaPropio.Id /T /F *> $null
        Remove-Item $ArchivoPid -ErrorAction SilentlyContinue
    }
    Write-Host "Tunel y servicios locales detenidos. GPU liberada." -ForegroundColor DarkGray
}
