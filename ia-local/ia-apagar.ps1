<#
.SYNOPSIS
    Apaga el servidor de modelos y Ollama, y libera la GPU.
#>
$ErrorActionPreference = "Continue"
. "$PSScriptRoot\comun.ps1"

if (Test-Path $PidServidor) {
    $pidTexto = (Get-Content $PidServidor -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($pidTexto -match '^\d+$') { & taskkill /PID $pidTexto /T /F *> $null }
    Remove-Item $PidServidor -ErrorAction SilentlyContinue
}

if (Test-Ollama) {
    try {
        $cargados = @((Invoke-RestMethod -Uri "$UrlOllama/api/ps").models | ForEach-Object { $_.name })
        foreach ($m in $cargados) {
            Write-Host "Liberando $m de la GPU ..." -ForegroundColor Cyan
            $cuerpo = @{ model = $m; keep_alive = 0 } | ConvertTo-Json
            Invoke-RestMethod -Uri "$UrlOllama/api/generate" -Method Post -Body $cuerpo -ContentType "application/json" -TimeoutSec 30 | Out-Null
        }
    } catch { }
}
if (Test-Path $ArchivoPid) {
    $pidOllama = (Get-Content $ArchivoPid -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($pidOllama -match '^\d+$') { & taskkill /PID $pidOllama /T /F *> $null }
    Remove-Item $ArchivoPid -ErrorAction SilentlyContinue
}
Get-Process -Name "ollama", "ollama app" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

Write-Host "IA local apagada y GPU liberada." -ForegroundColor Green
