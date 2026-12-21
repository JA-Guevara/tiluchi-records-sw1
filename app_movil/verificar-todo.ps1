# Verificación completa de la app móvil Flutter de TiluchiRecords.
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

function Paso([string]$titulo, [scriptblock]$accion) {
    Write-Host "`n== $titulo" -ForegroundColor Cyan
    & $accion
    if ($LASTEXITCODE -ne 0) { throw "Falló: $titulo (código $LASTEXITCODE)" }
}

Paso "1/3 Formato Dart" { dart format --output=none --set-exit-if-changed lib test }
Paso "2/3 Análisis estático (flutter analyze)" { flutter analyze }
Paso "3/3 Pruebas unitarias, widgets y arquitectura (flutter test)" { flutter test }

Write-Host "`nVerificación app_movil superada." -ForegroundColor Green
