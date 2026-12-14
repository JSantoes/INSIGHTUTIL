# Script de Inicializacao Completa - InsightUtil
# Inicia Backend, Frontend e Agente em janelas separadas com logs estruturados
# por data, servico e mensagem, e permite encerrar todos com Ctrl+C.

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

function U([string]$Text) {
    return [regex]::Replace($Text, '\\u([0-9A-Fa-f]{4})', {
        [char][Convert]::ToInt32($args[0].Groups[1].Value, 16)
    })
}

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host (U "  InsightUtil - Inicializa\u00E7\u00E3o Completa   ") -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se esta no diretorio correto
if (-not (Test-Path "app\main.py") -or -not (Test-Path "package.json")) {
    Write-Host (U "ERRO: Execute este script no diret\u00F3rio raiz do projeto INSIGHTUTIL.") -ForegroundColor Red
    exit 1
}

$projectRoot = (Get-Location).Path
. (Join-Path $projectRoot "scripts\logging-helper.ps1")
$logCtx = Initialize-InsightUtilLogging -ProjectRoot $projectRoot -ServiceName "ORQUESTRADOR"
$dateFolder = (Get-Date).ToString("yyyy-MM-dd")
$logsDir = Join-Path (Join-Path $projectRoot "logs") $dateFolder

$managedProcesses = @()

function Stop-ManagedProcesses {
    param([array]$Processes)

    Write-Host ""
    Write-ServiceLogLine -LogCtx $logCtx -Message "Encerrando todos os servidores (Backend, Frontend e Agente)..." -Color "Yellow"

    foreach ($item in $Processes) {
        $proc = $item.Process
        if ($null -ne $proc -and -not $proc.HasExited) {
            try {
                & taskkill /PID $proc.Id /T /F 2>$null | Out-Null
                Write-ServiceLogLine -LogCtx $logCtx -Message "[OK] $($item.Name) encerrado (PID $($proc.Id))." -Color "Green"
            } catch {
                try {
                    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
                } catch {}
            }
        }
    }

    Write-ServiceLogLine -LogCtx $logCtx -Message "Todos os servidores foram interrompidos." -Color "Cyan"
}

Write-ServiceLogLine -LogCtx $logCtx -Message "Iniciando Backend (FastAPI), Frontend (Vite) e Agente em janelas separadas..." -Color "Yellow"
Write-Host ""

try {
    $backendScript  = "`"$(Join-Path $projectRoot 'start-backend.ps1')`""
    $frontendScript = "`"$(Join-Path $projectRoot 'start-frontend.ps1')`""
    $agenteScript   = "`"$(Join-Path $projectRoot 'start-agente.ps1')`""

    # 1. Iniciar Backend em nova janela
    Write-ServiceLogLine -LogCtx $logCtx -Message "Iniciando Backend..." -Color "Green"
    $backendProc = Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-ExecutionPolicy", "Bypass", "-File", $backendScript) `
        -WorkingDirectory $projectRoot `
        -PassThru
    $managedProcesses += [PSCustomObject]@{
        Name         = "Backend"
        Process      = $backendProc
        LogFile      = Join-Path $logsDir "backend.log"
        ReportedExit = $false
    }

    # Aguardar backend responder em /api/v1/health antes de iniciar Frontend e Agente
    # (evita erros ECONNREFUSED no proxy do Vite enquanto pip/Alembic/Uvicorn finalizam)
    Write-Host (U "Aguardando backend ficar dispon\u00EDvel em http://127.0.0.1:8000/api/v1/health...") -ForegroundColor Yellow
    $backendReady = $false
    for ($i = 0; $i -lt 60; $i++) {
        if ($backendProc.HasExited) {
            Write-ServiceLogLine -LogCtx $logCtx -Message (U "[ERRO] Backend encerrou antes de ficar pronto (c\u00F3digo $($backendProc.ExitCode)). Veja logs\\$dateFolder\\backend.log") -Color "Red"
            break
        }
        try {
            $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($resp.StatusCode -eq 200) {
                $backendReady = $true
                break
            }
        } catch {}
        Start-Sleep -Seconds 1
    }
    if ($backendReady) {
        Write-ServiceLogLine -LogCtx $logCtx -Message (U "[OK] Backend pronto em http://127.0.0.1:8000.") -Color "Green"
    } elseif (-not $backendProc.HasExited) {
        Write-ServiceLogLine -LogCtx $logCtx -Message (U "[AVISO] Backend ainda inicializando ap\u00F3s 60s; continuando inicializa\u00E7\u00E3o dos demais servi\u00E7os...") -Color "Yellow"
    }

    # 2. Iniciar Frontend em nova janela
    Write-ServiceLogLine -LogCtx $logCtx -Message "Iniciando Frontend..." -Color "Green"
    $frontendProc = Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-ExecutionPolicy", "Bypass", "-File", $frontendScript) `
        -WorkingDirectory $projectRoot `
        -PassThru
    $managedProcesses += [PSCustomObject]@{
        Name         = "Frontend"
        Process      = $frontendProc
        LogFile      = Join-Path $logsDir "frontend.log"
        ReportedExit = $false
    }

    # Pequena pausa antes do agente
    Write-Host (U "Aguardando servi\u00E7os iniciarem...") -ForegroundColor Yellow
    Start-Sleep -Seconds 2

    # 3. Iniciar Agente em nova janela
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "Iniciando Agente de coleta de m\u00E9tricas...") -Color "Green"
    $agenteProc = Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-ExecutionPolicy", "Bypass", "-File", $agenteScript) `
        -WorkingDirectory $projectRoot `
        -PassThru
    $managedProcesses += [PSCustomObject]@{
        Name         = "Agente"
        Process      = $agenteProc
        LogFile      = Join-Path $logsDir "agente.log"
        ReportedExit = $false
    }

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host (U "  Aplica\u00E7\u00E3o Iniciada com Sucesso!        ") -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Backend:  http://localhost:8000" -ForegroundColor Cyan
    Write-Host "Docs API: http://localhost:8000/docs" -ForegroundColor Cyan
    Write-Host "Frontend: http://localhost:3000" -ForegroundColor Cyan
    Write-Host (U "Agente:   coleta de m\u00E9tricas a cada 2s (via WebSocket)") -ForegroundColor Cyan
    Write-Host ""
    Write-Host ("Logs unificados: " + $logCtx.UnifiedLogPath) -ForegroundColor DarkCyan
    Write-Host ("Pasta de logs:   " + $logsDir) -ForegroundColor DarkCyan
    Write-Host ""
    Write-Host "Acesse http://localhost:3000 no seu navegador." -ForegroundColor Yellow
    Write-Host "Pressione Ctrl+C nesta janela para interromper TODOS os servidores." -ForegroundColor Yellow
    Write-Host (U "(Tamb\u00E9m \u00E9 poss\u00EDvel pressionar Ctrl+C em cada janela individual.)") -ForegroundColor DarkGray
    Write-Host ""

    # Mantem o orquestrador ativo monitorando os processos ate Ctrl+C ou encerramento de todos
    while ($true) {
        $algumAtivo = $false
        foreach ($item in $managedProcesses) {
            if ($null -ne $item.Process) {
                $item.Process.Refresh()
                if (-not $item.Process.HasExited) {
                    $algumAtivo = $true
                } elseif (-not $item.ReportedExit) {
                    $item.ReportedExit = $true
                    $exitCode = $item.Process.ExitCode
                    Write-ServiceLogLine -LogCtx $logCtx -Message (U "[AVISO] $($item.Name) encerrado (c\u00F3digo $exitCode).") -Color "Yellow"
                    if ($exitCode -ne 0 -and $exitCode -ne -1073741510 -and (Test-Path $item.LogFile)) {
                        Write-Host (U "  \u00DAltimas linhas de $($item.LogFile):") -ForegroundColor Red
                        Get-Content -Path $item.LogFile -Tail 10 -Encoding UTF8 | ForEach-Object {
                            Write-Host ("    " + $_) -ForegroundColor DarkRed
                        }
                    }
                }
            }
        }
        if (-not $algumAtivo) {
            break
        }
        Start-Sleep -Milliseconds 350
    }
}
finally {
    Stop-ManagedProcesses -Processes $managedProcesses
}
