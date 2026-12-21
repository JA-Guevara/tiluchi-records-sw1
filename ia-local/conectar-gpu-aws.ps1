<#
.SYNOPSIS
    Todo en una sola terminal: enciende Ollama (:11434), el servidor de modelos GPU (:8100)
    y abre el tunel SSH inverso hacia AWS con verificacion TCP, reconexion automatica
    y logs en vivo de todas las peticiones y uso de GPU.
    Al pulsar Ctrl+C cierra el tunel y apaga los servicios iniciados por este script.
.EXAMPLE
    .\conectar-gpu-aws.ps1 -HostAws "3.137.160.245" -ClavePem "D:\ruta\clave-django-aws.pem"
    .\conectar-gpu-aws.ps1 -HostAws "3.137.160.245"
    .\conectar-gpu-aws.ps1 -HostAws "3.137.160.245" -SoloTunel
    .\conectar-gpu-aws.ps1 -HostAws "3.137.160.245" -SinLogs
#>
param(
    [string]$HostAws = $env:TILUCHI_AWS_HOST,
    [string]$ClavePem = "",
    [string]$Usuario = "ubuntu",
    [switch]$SoloTunel,
    [switch]$SinLogs
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
. "$PSScriptRoot\comun.ps1"

if (-not $HostAws) {
    Write-Host "ERROR: Debes indicar -HostAws (o definir TILUCHI_AWS_HOST)." -ForegroundColor Red
    Write-Host 'Ejemplo: .\conectar-gpu-aws.ps1 -HostAws "3.137.160.245" -ClavePem "D:\ruta\clave.pem"' -ForegroundColor Yellow
    exit 1
}

# Localizar clave .pem automaticamente si no se paso por parametro
if (-not $ClavePem) {
    $padre1 = Split-Path $PSScriptRoot -Parent
    $padre2 = Split-Path $padre1 -Parent
    $padre3 = Split-Path $padre2 -Parent
    $candidatosPem = @(
        (Join-Path $env:USERPROFILE ".ssh\clave-django-aws.pem"),
        (Join-Path $padre2 "clave-django-aws.pem"),
        (Join-Path $padre3 "clave-django-aws.pem")
    )
    foreach ($c in $candidatosPem) {
        if ($c -and (Test-Path -LiteralPath $c)) {
            $ClavePem = $c
            break
        }
    }
}
if (-not $ClavePem -or -not (Test-Path -LiteralPath $ClavePem)) {
    throw "No se encontro la clave SSH (.pem). Pasala con -ClavePem `"ruta\clave.pem`""
}

$cmdSsh = Get-Command ssh -ErrorAction SilentlyContinue
if (-not $cmdSsh) {
    throw "OpenSSH (ssh) no esta disponible en el PATH."
}
$sshExe = $cmdSsh.Source

$ollamaPropio = $null
$servidorPropio = $null
$procesoSsh = $null
$env:PYTHONUNBUFFERED = "1"

try {
    if (-not $SoloTunel) {
        # 1. Ollama (:11434)
        if (Test-Ollama) {
            Write-Host "[OK] Ollama (:11434) ya estaba encendido; se reutiliza." -ForegroundColor Green
            if (-not $SinLogs) {
                Write-Host "     (Sus logs estan en la terminal donde lo iniciaste; para verlos aqui, ejecuta antes .\ia-apagar.ps1)" -ForegroundColor DarkGray
            }
        } else {
            Assert-OllamaInstalado
            New-Item -ItemType Directory -Force -Path $env:OLLAMA_MODELS | Out-Null
            Write-Host "[1/3] Encendiendo Ollama (:11434) con modelos en $env:OLLAMA_MODELS ..." -ForegroundColor Cyan
            if ($SinLogs) {
                $ollamaPropio = Start-Process -FilePath $OllamaExe -ArgumentList "serve" -WindowStyle Hidden -PassThru
            } else {
                $ollamaPropio = Start-Process -FilePath $OllamaExe -ArgumentList "serve" -NoNewWindow -PassThru
            }
            $null = $ollamaPropio.Handle
            Set-Content -Path $ArchivoPid -Value $ollamaPropio.Id
            if (-not (Wait-Ollama 25)) {
                throw "Ollama no respondio en 25 s."
            }
            Write-Host "[OK] Ollama listo en $UrlOllama" -ForegroundColor Green
        }

        # 2. Servidor de modelos GPU (:8100)
        if (Test-Servidor) {
            Write-Host "[OK] Servidor de modelos (:8100) ya estaba encendido; se reutiliza." -ForegroundColor Green
            if (-not $SinLogs) {
                Write-Host "     (Sus logs estan en la terminal donde lo iniciaste; para verlos aqui, ejecuta antes .\ia-apagar.ps1)" -ForegroundColor DarkGray
            }
        } else {
            if (-not (Test-ServidorInstalado)) {
                throw "Servidor de modelos no instalado. Ejecuta primero .\ia-instalar.ps1"
            }
            Write-Host "[2/3] Encendiendo servidor de modelos GPU (:8100)..." -ForegroundColor Cyan
            if ($SinLogs) {
                $logOut = Join-Path $Raiz "servidor_tunel.out.log"
                $logErr = Join-Path $Raiz "servidor_tunel.err.log"
                $servidorPropio = Start-Process -FilePath $PythonVenv `
                    -ArgumentList "-u", "-m", "servidor" `
                    -WorkingDirectory $Raiz `
                    -WindowStyle Hidden `
                    -RedirectStandardOutput $logOut `
                    -RedirectStandardError $logErr `
                    -PassThru
            } else {
                $servidorPropio = Start-Process -FilePath $PythonVenv `
                    -ArgumentList "-u", "-m", "servidor" `
                    -WorkingDirectory $Raiz `
                    -NoNewWindow `
                    -PassThru
            }
            $null = $servidorPropio.Handle
            Set-Content -Path $PidServidor -Value $servidorPropio.Id
            if (-not (Wait-Url "$UrlServidor/salud" 60)) {
                throw "El servidor de modelos (:8100) no respondio en 60 s."
            }
            Write-Host "[OK] Servidor de modelos listo en $UrlServidor" -ForegroundColor Green
        }
    } else {
        if (-not (Test-Ollama)) {
            Write-Host "[AVISO] Ollama (:11434) no responde localmente." -ForegroundColor Yellow
        }
        if (-not (Test-Servidor)) {
            Write-Host "[AVISO] Servidor de modelos (:8100) no responde localmente." -ForegroundColor Yellow
        }
    }

    # Consultar resumen de GPU y modelos activos para el panel inicial
    $gpuTexto = "No disponible"
    try {
        $saludLocal = Invoke-RestMethod -Uri "$UrlServidor/salud" -TimeoutSec 3
        $gpuTexto = $saludLocal.gpu
    } catch { }

    $modelosOllama = "Ninguno"
    try {
        $tags = Invoke-RestMethod -Uri "$UrlOllama/api/tags" -TimeoutSec 3
        $nombres = @($tags.models | ForEach-Object { $_.name })
        if ($nombres.Count -gt 0) { $modelosOllama = ($nombres -join ", ") }
    } catch { }

    $dominioSslip = "tiluchi-$($HostAws -replace '\.', '-').sslip.io"

    Write-Host ""
    Write-Host "====================================================================" -ForegroundColor Green
    Write-Host "  [3/3] TUNEL SSH INVERSO GPU -> $Usuario@$HostAws" -ForegroundColor Green
    Write-Host "  VM 127.0.0.1:8100   <==>  Tu PC 127.0.0.1:8100  (Modelos GPU)" -ForegroundColor Cyan
    Write-Host "  VM 127.0.0.1:11434  <==>  Tu PC 127.0.0.1:11434 (Ollama)" -ForegroundColor Cyan
    Write-Host "  GPU detectada:      $gpuTexto" -ForegroundColor White
    Write-Host "  Modelos Ollama:     $modelosOllama" -ForegroundColor White
    Write-Host "  Swagger local GPU:  $UrlServidor/docs" -ForegroundColor DarkCyan
    Write-Host "  Salud en vivo AWS:  https://$dominioSslip/salud" -ForegroundColor DarkCyan
    Write-Host "  Para desconectar:   Ctrl+C (cierra tunel y libera la GPU)" -ForegroundColor Yellow
    Write-Host "====================================================================" -ForegroundColor Green
    Write-Host ""

    $sshArgs = @(
        "-i", "`"$ClavePem`"",
        "-n",
        "-N",
        "-o", "ConnectTimeout=15",
        "-o", "ExitOnForwardFailure=yes",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=3",
        "-o", "StrictHostKeyChecking=accept-new",
        "-R", "127.0.0.1:8100:127.0.0.1:8100",
        "-R", "127.0.0.1:11434:127.0.0.1:11434",
        "${Usuario}@${HostAws}"
    )

    while ($true) {
        $hora = Get-Date -Format "HH:mm:ss"
        Write-Host "[$hora] Conectando tunel cifrado (:8100 y :11434) con $Usuario@$HostAws ..." -ForegroundColor Cyan
        $procesoSsh = Start-Process -FilePath $sshExe -ArgumentList $sshArgs -NoNewWindow -PassThru
        $null = $procesoSsh.Handle

        # Confirmar que el socket TCP quedo Established y los puertos remotos -R se enlazaron
        $conectado = $false
        $limite = (Get-Date).AddSeconds(20)
        while (-not $procesoSsh.HasExited -and (Get-Date) -lt $limite) {
            $tcp = Get-NetTCPConnection -OwningProcess $procesoSsh.Id -State Established -ErrorAction SilentlyContinue
            if ($tcp) {
                for ($i = 0; $i -lt 5; $i++) {
                    if ($procesoSsh.HasExited) { break }
                    Start-Sleep -Milliseconds 300
                }
                if (-not $procesoSsh.HasExited) {
                    $conectado = $true
                }
                break
            }
            Start-Sleep -Milliseconds 250
        }

        if ($conectado) {
            $horaOk = Get-Date -Format "HH:mm:ss"
            Write-Host "[$horaOk] TUNEL CONECTADO Y ACTIVO (SSH PID $($procesoSsh.Id)) -> $Usuario@$HostAws" -ForegroundColor Green
            if (-not $SinLogs -and ($ollamaPropio -or $servidorPropio)) {
                Write-Host "[$horaOk] Seguimiento en vivo de peticiones (:8100 GPU y :11434 Ollama) visible abajo:" -ForegroundColor DarkCyan
            }
        }

        $avisoOllama = $false
        $avisoServidor = $false
        while (-not $procesoSsh.HasExited) {
            if ($ollamaPropio -and $ollamaPropio.HasExited -and -not $avisoOllama) {
                $h = Get-Date -Format "HH:mm:ss"
                Write-Host "[$h] AVISO: Ollama (:11434) se detuvo inesperadamente." -ForegroundColor Yellow
                $avisoOllama = $true
            }
            if ($servidorPropio -and $servidorPropio.HasExited -and -not $avisoServidor) {
                $h = Get-Date -Format "HH:mm:ss"
                Write-Host "[$h] AVISO: Servidor de modelos (:8100) se detuvo inesperadamente." -ForegroundColor Yellow
                $avisoServidor = $true
            }
            Start-Sleep -Milliseconds 500
        }

        $rc = $procesoSsh.ExitCode
        $horaFin = Get-Date -Format "HH:mm:ss"
        Write-Host "[$horaFin] Tunel desconectado (codigo $rc). Reintentando en 5 s (Ctrl+C para salir)..." -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    }
} finally {
    Write-Host ""
    Write-Host "Cerrando tunel y liberando GPU..." -ForegroundColor DarkGray
    if ($procesoSsh -and -not $procesoSsh.HasExited) {
        Stop-Process -Id $procesoSsh.Id -Force -ErrorAction SilentlyContinue
    }
    if ($servidorPropio -and -not $servidorPropio.HasExited) {
        & taskkill /PID $servidorPropio.Id /T /F *> $null
        Remove-Item $PidServidor -ErrorAction SilentlyContinue
    }
    if ($ollamaPropio -and -not $ollamaPropio.HasExited) {
        & taskkill /PID $ollamaPropio.Id /T /F *> $null
        Remove-Item $ArchivoPid -ErrorAction SilentlyContinue
    }
    Write-Host "Tunel y servicios locales detenidos. GPU liberada (AWS sigue activo con Gemini de respaldo)." -ForegroundColor Green
}
