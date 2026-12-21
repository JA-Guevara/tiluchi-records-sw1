<#
.SYNOPSIS
    Verifica la arquitectura, formato, análisis estático y pruebas de todo el repositorio TiluchiRecords.
.PARAMETER OmitirIaLocal
    Omite las pruebas de ia-local (útil si el entorno virtual de ia-local no está instalado en la máquina).
#>
param(
    [switch]$OmitirIaLocal
)

$ErrorActionPreference = "Stop"
$raiz = $PSScriptRoot
$resumen = @()

function Ejecutar-Paso {
    param(
        [string]$Nombre,
        [string]$Directorio,
        [scriptblock]$Accion
    )
    Write-Host "`n============================================================" -ForegroundColor Cyan
    Write-Host "  $Nombre" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
    Push-Location -LiteralPath $Directorio
    try {
        & $Accion
        if ($LASTEXITCODE -ne 0) {
            throw "Falló '$Nombre' (código $LASTEXITCODE)"
        }
        $script:resumen += [pscustomobject]@{ Modulo = $Nombre; Estado = "OK" }
    } finally {
        Pop-Location
    }
}

Ejecutar-Paso -Nombre "1/4 Backend (FastAPI + Clean + import-linter)" -Directorio (Join-Path $raiz "backend") -Accion {
    .\verificar-todo.ps1 -SoloLocales
}

Ejecutar-Paso -Nombre "2/4 Web (React 19 + OpenAPI + Vitest + Build)" -Directorio (Join-Path $raiz "web") -Accion {
    npm run formato:revisar
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    npm run verificar
}

Ejecutar-Paso -Nombre "3/4 App Móvil (Flutter + Clean + Tests)" -Directorio (Join-Path $raiz "app_movil") -Accion {
    .\verificar-todo.ps1
}

if (-not $OmitirIaLocal) {
    $pyIa = Join-Path $raiz "ia-local\.venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $pyIa) {
        Ejecutar-Paso -Nombre "4/4 IA Local (Pruebas de contrato sin GPU)" -Directorio (Join-Path $raiz "ia-local") -Accion {
            & $pyIa -m unittest discover -s servidor\pruebas -t .
        }
    } else {
        Write-Host "`n[OMITIDO] ia-local/.venv no encontrado; se omiten pruebas locales de ia-local." -ForegroundColor Yellow
        $resumen += [pscustomobject]@{ Modulo = "4/4 IA Local"; Estado = "OMITIDO (.venv)" }
    }
}

Write-Host "`n============================================================" -ForegroundColor Green
Write-Host "  RESUMEN DE VERIFICACIÓN INTEGRAL — TILUCHIRECORDS" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
$resumen | Format-Table -AutoSize
