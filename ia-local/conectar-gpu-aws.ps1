<#
.SYNOPSIS
    Conecta la IA local (Ollama :11434 + Servidor de modelos GPU :8100) con la VM de AWS
    mediante un tunel SSH inverso cifrado, con seguimiento en vivo de puertos, peticiones y GPU.
    Si Ollama o el servidor de modelos estan apagados, los enciende automaticamente en esta terminal.
    Al pulsar Ctrl+C cierra el tunel y libera la GPU; la VM sigue activa con Gemini como respaldo.
.EXAMPLE
    .\conectar-gpu-aws.ps1
    .\conectar-gpu-aws.ps1 -SinPrecarga
    .\conectar-gpu-aws.ps1 -SoloTunel
    .\conectar-gpu-aws.ps1 -SinLogs
    .\conectar-gpu-aws.ps1 -HostAws "3.137.160.245" -ClavePem "D:\ruta\clave-django-aws.pem"
#>
param(
    [string]$HostAws = "",
    [string]$ClavePem = "",
    [string]$Usuario = "ubuntu",
    [switch]$SinPrecarga,
    [switch]$SoloTunel,
    [switch]$SinLogs
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
. "$PSScriptRoot\comun.ps1"

# 1. Resolver HostAws sin escribir IPs fijas en Git:
#    parametro -> variable TILUCHI_AWS_HOST -> archivo local .aws-host (ignorado por Git)
$archivoHost = Join-Path $PSScriptRoot ".aws-host"
if (-not $HostAws -and $env:TILUCHI_AWS_HOST) {
    $HostAws = $env:TILUCHI_AWS_HOST.Trim()
}
if (-not $HostAws -and (Test-Path -LiteralPath $archivoHost)) {
    $HostAws = (Get-Content -LiteralPath $archivoHost -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($HostAws) { $HostAws = $HostAws.Trim() }
}
if (-not $HostAws) {
    Write-Host "ERROR: No se encontro la IP/host de AWS." -ForegroundColor Red
    Write-Host 'Pasala una vez con: .\conectar-gpu-aws.ps1 -HostAws "TU_IP_AWS"' -ForegroundColor Yellow
    Write-Host "(Se guardara localmente en ia-local\.aws-host para no volver a escribirla.)" -ForegroundColor DarkGray
    exit 1
}
Set-Content -LiteralPath $archivoHost -Value $HostAws -Encoding ASCII

# 2. Localizar clave .pem automaticamente si no se paso por parametro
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
    Write-Host "ERROR: No se encontro clave-django-aws.pem." -ForegroundColor Red
    Write-Host 'Pasala con: .\conectar-gpu-aws.ps1 -ClavePem "D:\ruta\clave-django-aws.pem"' -ForegroundColor Yellow
    exit 1
}

$cmdSsh = Get-Command ssh -ErrorAction SilentlyContinue
if (-not $cmdSsh) {
    Write-Host "ERROR: OpenSSH (ssh) no esta disponible en el PATH." -ForegroundColor Red
    exit 1
}
$sshExe = $cmdSsh.Source

$ollamaPropio = $null
$servidorPropio = $null
$procesoSsh = $null
$env:PYTHONUNBUFFERED = "1"

try {
    # 3. Asegurar que Ollama (:11434) y el servidor de modelos GPU (:8100) esten encendidos
    if (-not $SoloTunel) {
        Assert-OllamaInstalado
        if (Test-Ollama) {
            Write-Host "Ollama local ya estaba encendido en $UrlOllama (se reutilizara)." -ForegroundColor Green
            if (-not $SinLogs) {
                Write-Host "  (Sus logs de endpoints se muestran en la terminal donde lo iniciaste; para verlos aqui, ejecuta antes .\ia-apagar.ps1)" -ForegroundColor DarkGray
            }
        } else {
            New-Item -ItemType Directory -Force -Path $env:OLLAMA_MODELS | Out-Null
            Write-Host "[1/3] Encendiendo Ollama local (modelos en $env:OLLAMA_MODELS) ..." -ForegroundColor Cyan
            if ($SinLogs) {
                $ollamaPropio = Start-Process -FilePath $OllamaExe -ArgumentList "serve" -WindowStyle Hidden -PassThru
            } else {
                $ollamaPropio = Start-Process -FilePath $OllamaExe -ArgumentList "serve" -NoNewWindow -PassThru
            }
            $null = $ollamaPropio.Handle
            Set-Content -Path $ArchivoPid -Value $ollamaPropio.Id

            if (-not (Wait-Ollama 25)) {
                throw "Ollama local no respondio en 25 s."
            }

            $instalados = @((Invoke-RestMethod -Uri "$UrlOllama/api/tags").models | ForEach-Object { $_.name })
            $configurados = @(Get-ModelosConfigurados)
            $principal = if ($configurados.Count -gt 0) { $configurados[0] } else { $null }
            if (-not $SinPrecarga -and $principal -and $instalados -contains $principal) {
                Write-Host "Precargando $principal en la GPU ..." -ForegroundColor Cyan
                $cuerpo = @{ model = $principal; keep_alive = $env:OLLAMA_KEEP_ALIVE } | ConvertTo-Json
                Invoke-RestMethod -Uri "$UrlOllama/api/generate" -Method Post -Body $cuerpo -ContentType "application/json" -TimeoutSec 120 | Out-Null
            }
            Write-Host "[OK] Ollama local listo en $UrlOllama" -ForegroundColor Green
        }

        if (Test-Servidor) {
            Write-Host "Servidor de modelos GPU ya estaba encendido en $UrlServidor (se reutilizara)." -ForegroundColor Green
            if (-not $SinLogs) {
                Write-Host "  (Sus logs se muestran en la terminal donde lo iniciaste; para verlos aqui, ejecuta antes .\ia-apagar.ps1)" -ForegroundColor DarkGray
            }
        } else {
            if (-not (Test-ServidorInstalado)) {
                throw "Servidor de modelos no instalado. Ejecuta primero .\ia-instalar.ps1"
            }
            Write-Host "[2/3] Encendiendo servidor de modelos GPU ($UrlServidor) ..." -ForegroundColor Cyan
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
            Write-Host "[OK] Servidor de modelos GPU listo en $UrlServidor" -ForegroundColor Green
        }
    } else {
        if (-not (Test-Ollama)) {
            Write-Host "AVISO: Ollama local no responde en $UrlOllama. El tunel se abrira igualmente." -ForegroundColor Yellow
        }
        if (-not (Test-Servidor)) {
            Write-Host "AVISO: Servidor de modelos no responde en $UrlServidor. El tunel se abrira igualmente." -ForegroundColor Yellow
        }
    }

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

    # 4. Abrir tunel SSH inverso con confirmacion TCP y reconexion automatica
    Write-Host ""
    Write-Host "==================================================================" -ForegroundColor Green
    Write-Host "  TUNEL SSH INVERSO GPU -> VM AWS ($Usuario@$HostAws)" -ForegroundColor Green
    Write-Host "  VM 127.0.0.1:8100   <==>  Tu PC 127.0.0.1:8100  (Modelos GPU)" -ForegroundColor Cyan
    Write-Host "  VM 127.0.0.1:11434  <==>  Tu PC 127.0.0.1:11434 (Ollama)" -ForegroundColor Cyan
    Write-Host "  GPU detectada:      $gpuTexto" -ForegroundColor White
    Write-Host "  Modelos Ollama:     $modelosOllama" -ForegroundColor White
    Write-Host "  Web publica:        https://$dominioSslip/" -ForegroundColor Cyan
    Write-Host "  Salud en vivo:      https://$dominioSslip/salud" -ForegroundColor DarkCyan
    Write-Host "  Swagger GPU local:  $UrlServidor/docs" -ForegroundColor DarkCyan
    Write-Host "  Para desconectar:   pulsa Ctrl+C (la VM vuelve a Gemini sola)" -ForegroundColor Yellow
    Write-Host "==================================================================" -ForegroundColor Green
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
                Write-Host "[$horaOk] Logs en vivo de Ollama (/api/tags, /api/chat) y GPU (:8100 /audio, /imagenes, /rostros) visibles abajo:" -ForegroundColor DarkCyan
            }
        }

        $avisoOllama = $false
        $avisoServidor = $false
        while (-not $procesoSsh.HasExited) {
            if ($ollamaPropio -and $ollamaPropio.HasExited -and -not $avisoOllama) {
                $h = Get-Date -Format "HH:mm:ss"
                Write-Host "[$h] AVISO: Ollama local (:11434) se detuvo inesperadamente." -ForegroundColor Yellow
                $avisoOllama = $true
            }
            if ($servidorPropio -and $servidorPropio.HasExited -and -not $avisoServidor) {
                $h = Get-Date -Format "HH:mm:ss"
                Write-Host "[$h] AVISO: Servidor de modelos GPU (:8100) se detuvo inesperadamente." -ForegroundColor Yellow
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
    Write-Host "Cerrando conexion con la VM..." -ForegroundColor DarkGray
    if ($procesoSsh -and -not $procesoSsh.HasExited) {
        Stop-Process -Id $procesoSsh.Id -Force -ErrorAction SilentlyContinue
    }
    if ($servidorPropio -and -not $servidorPropio.HasExited) {
        & taskkill /PID $servidorPropio.Id /T /F *> $null
        Remove-Item $PidServidor -ErrorAction SilentlyContinue
        Write-Host "Servidor de modelos GPU (:8100) apagado." -ForegroundColor DarkGray
    }
    if ($ollamaPropio -and -not $ollamaPropio.HasExited) {
        & taskkill /PID $ollamaPropio.Id /T /F *> $null
        Remove-Item $ArchivoPid -ErrorAction SilentlyContinue
        Write-Host "Ollama local (:11434) apagado y GPU liberada." -ForegroundColor DarkGray
    }
    Write-Host "Listo. La VM en https://$dominioSslip/ sigue activa usando Gemini como respaldo." -ForegroundColor Green
}
