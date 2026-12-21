<#
.SYNOPSIS
    Enciende la IA local (si no esta activa) y abre el tunel SSH inverso hacia el servidor AWS
    para que la produccion en nube use tu GPU NVIDIA (puertos 8100 y 11434).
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

if (-not (Test-Path -LiteralPath $ClavePem)) {
    throw "No se encontro la clave SSH en: $ClavePem"
}

function Probar-PuertoLocal([int]$puerto) {
    try {
        $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$puerto/salud" -TimeoutSec 2 -UseBasicParsing -ErrorAction SilentlyContinue
        return $resp.StatusCode -eq 200
    } catch {
        return $false
    }
}

if (-not $SoloTunel) {
    if (-not (Probar-PuertoLocal 8100)) {
        Write-Host "Iniciando ia-local en una ventana separada..." -ForegroundColor Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $PSScriptRoot "ia-encender.ps1")
        Write-Host "Esperando a que el servidor de modelos (:8100) responda..." -ForegroundColor Yellow
        $listo = $false
        for ($i = 0; $i -lt 45; $i++) {
            if (Probar-PuertoLocal 8100) {
                $listo = $true
                break
            }
            Start-Sleep -Seconds 2
        }
        if (-not $listo) {
            Write-Host "Aviso: :8100 aun esta arrancando; se abrira el tunel igualmente." -ForegroundColor Yellow
        } else {
            Write-Host "Servidor de modelos (:8100) listo." -ForegroundColor Green
        }
    } else {
        Write-Host "ia-local (:8100) ya esta encendido." -ForegroundColor Green
    }
}

Write-Host "`n============================================================" -ForegroundColor Green
Write-Host "  TUNEL GPU INVERSO -> $Usuario@$HostAws" -ForegroundColor Green
Write-Host "  Puertos expuestos al servidor AWS: :8100 (modelos) y :11434 (Ollama)" -ForegroundColor Green
Write-Host "  Presiona Ctrl+C para cerrar el tunel." -ForegroundColor Green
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
