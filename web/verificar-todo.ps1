$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
function Paso($titulo, [scriptblock]$accion) {
 Write-Host "`n== $titulo" -ForegroundColor Cyan
 & $accion
 if ($LASTEXITCODE -ne 0) { throw "Falló: $titulo (código $LASTEXITCODE)" }
}
Paso "Contrato y arquitectura (sin dependencias)" { node scripts/verificar-contrato.mjs }
if (!(Test-Path -LiteralPath "node_modules/.bin/tsc.cmd")) {
 throw "Faltan dependencias. Ejecuta npm ci desde tu terminal y repite."
}
Paso "Tipos actualizados desde OpenAPI" { npm run api:generar }
Paso "Formato" { npm run formato:revisar }
Paso "Lint" { npm run lint }
Paso "Pruebas unitarias y componentes" { npm run test }
Paso "Compilación de producción" { npm run build }
Paso "Playwright" { npm run test:e2e }
Write-Host "`nVerificación web superada. Los flujos con IA real se validan por separado." -ForegroundColor Green
