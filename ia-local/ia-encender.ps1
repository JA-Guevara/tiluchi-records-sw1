<#
.SYNOPSIS
    Enciende la IA local en ESTA terminal: Ollama (:11434) y el servidor de modelos (:8100).
    Ctrl+C o .\ia-apagar.ps1 (en otra terminal) los apagan y liberan la GPU.
.EXAMPLE
    .\ia-encender.ps1
    .\ia-encender.ps1 -SinServidor    # solo Ollama
    .\ia-encender.ps1 -SinPrecarga    # no carga Qwen en la GPU al inicio
#>
param([switch]$SinServidor, [switch]$SinPrecarga)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\comun.ps1"
Assert-OllamaInstalado

if (Test-Ollama) {
    Write-Host "Ya hay un Ollama respondiendo en $UrlOllama." -ForegroundColor Yellow
    Write-Host "Puede ser otro Ollama abierto (por ejemplo, el de la bandeja, con otra carpeta de modelos)."
    Write-Host "Apágalo (su ia-apagar.ps1 o 'Quit Ollama') y vuelve a intentar."
    exit 1
}

New-Item -ItemType Directory -Force -Path $env:OLLAMA_MODELS | Out-Null
Write-Host "Encendiendo Ollama (modelos en $env:OLLAMA_MODELS) ..." -ForegroundColor Cyan
$ollama = Start-Process -FilePath $OllamaExe -ArgumentList "serve" -NoNewWindow -PassThru
Set-Content -Path $ArchivoPid -Value $ollama.Id
$servidor = $null

try {
    if (-not (Wait-Ollama 20)) { throw "Ollama no respondió en 20 s." }

    $instalados   = @((Invoke-RestMethod -Uri "$UrlOllama/api/tags").models | ForEach-Object { $_.name })
    $configurados = @(Get-ModelosConfigurados)
    $faltan = @($configurados | Where-Object { $instalados -notcontains $_ })
    if ($faltan.Count -gt 0) {
        Write-Host "Faltan modelos de Ollama: $($faltan -join ', ')  ->  ollama pull <modelo>" -ForegroundColor Yellow
    }
    $principal = if ($configurados.Count -gt 0) { $configurados[0] } else { $null }
    if (-not $SinPrecarga -and $principal -and $instalados -contains $principal) {
        Write-Host "Precargando $principal en la GPU ..." -ForegroundColor Cyan
        $cuerpo = @{ model = $principal; keep_alive = $env:OLLAMA_KEEP_ALIVE } | ConvertTo-Json
        Invoke-RestMethod -Uri "$UrlOllama/api/generate" -Method Post -Body $cuerpo -ContentType "application/json" -TimeoutSec 120 | Out-Null
    }

    if (-not $SinServidor) {
        if (Test-ServidorInstalado) {
            Write-Host "Encendiendo el servidor de modelos ..." -ForegroundColor Cyan
            $servidor = Start-Process -FilePath $PythonVenv -ArgumentList "-m", "servidor" -WorkingDirectory $Raiz -NoNewWindow -PassThru
            Set-Content -Path $PidServidor -Value $servidor.Id
            if (-not (Wait-Url "$UrlServidor/salud" 60)) { Write-Host "El servidor de modelos no respondió (revisa los mensajes de arriba)." -ForegroundColor Yellow }
        } else {
            Write-Host "Servidor de modelos no instalado todavía: ejecuta .\ia-instalar.ps1" -ForegroundColor Yellow
        }
    }

    Write-Host ""
    Write-Host "IA local encendida" -ForegroundColor Green
    Write-Host "  Ollama:               $UrlOllama"
    if ($servidor) { Write-Host "  Servidor de modelos:  $UrlServidor   ·   probar en el navegador: $UrlServidor/docs" }
    Write-Host "  Apagar:               Ctrl+C aquí  o  .\ia-apagar.ps1"
    Write-Host ""
    Wait-Process -Id $ollama.Id
}
finally {
    if ($servidor -and -not $servidor.HasExited) { & taskkill /PID $servidor.Id /T /F *> $null }
    Remove-Item $PidServidor -ErrorAction SilentlyContinue
    if (-not $ollama.HasExited) { & taskkill /PID $ollama.Id /T /F *> $null }
    Remove-Item $ArchivoPid -ErrorAction SilentlyContinue
    Write-Host "IA local apagada." -ForegroundColor DarkGray
}
