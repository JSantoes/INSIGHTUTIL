# Script de Inicializacao Completa - InsightUtil
# Inicia Backend, Frontend e Agente em janelas separadas e permite encerrar
# todos os servidores de uma vez pressionando Ctrl+C nesta janela.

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
$managedProcesses = @()

function Stop-ManagedProcesses {
    param([array]$Processes)

    Write-Host ""
    Write-Host "Encerrando todos os servidores (Backend, Frontend e Agente)..." -ForegroundColor Yellow

    foreach ($item in $Processes) {
        $proc = $item.Process
        if ($null -ne $proc -and -not $proc.HasExited) {
            try {
                & taskkill /PID $proc.Id /T /F 2>$null | Out-Null
                Write-Host "  [OK] $($item.Name) encerrado (PID $($proc.Id))." -ForegroundColor Green
            } catch {
                try {
                    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
                } catch {}
            }
        }
    }

    Write-Host "Todos os servidores foram interrompidos." -ForegroundColor Cyan
}

Write-Host "Iniciando o Backend (FastAPI), o Frontend (Vite) e o Agente em janelas separadas..." -ForegroundColor Yellow
Write-Host ""

try {
    $backendScript  = "`"$(Join-Path $projectRoot 'start-backend.ps1')`""
    $frontendScript = "`"$(Join-Path $projectRoot 'start-frontend.ps1')`""
    $agenteScript   = "`"$(Join-Path $projectRoot 'start-agente.ps1')`""

    # 1. Iniciar Backend em nova janela
    Write-Host "Iniciando Backend..." -ForegroundColor Green
    $backendProc = Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-ExecutionPolicy", "Bypass", "-File", $backendScript) `
        -WorkingDirectory $projectRoot `
        -PassThru
    $managedProcesses += [PSCustomObject]@{ Name = "Backend"; Process = $backendProc; ReportedExit = $false }

    # Aguardar inicializacao do backend
    Write-Host "Aguardando backend iniciar..." -ForegroundColor Yellow
    Start-Sleep -Seconds 3

    # 2. Iniciar Frontend em nova janela
    Write-Host "Iniciando Frontend..." -ForegroundColor Green
    $frontendProc = Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-ExecutionPolicy", "Bypass", "-File", $frontendScript) `
        -WorkingDirectory $projectRoot `
        -PassThru
    $managedProcesses += [PSCustomObject]@{ Name = "Frontend"; Process = $frontendProc; ReportedExit = $false }

    # Pequena pausa antes do agente
    Write-Host (U "Aguardando servi\u00E7os iniciarem...") -ForegroundColor Yellow
    Start-Sleep -Seconds 2

    # 3. Iniciar Agente em nova janela (instancia unica)
    Write-Host (U "Iniciando Agente de coleta de m\u00E9tricas...") -ForegroundColor Green
    $agenteProc = Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-ExecutionPolicy", "Bypass", "-File", $agenteScript) `
        -WorkingDirectory $projectRoot `
        -PassThru
    $managedProcesses += [PSCustomObject]@{ Name = "Agente"; Process = $agenteProc; ReportedExit = $false }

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
                    Write-Host (U "  [AVISO] $($item.Name) encerrado (c\u00F3digo $($item.Process.ExitCode)).") -ForegroundColor Yellow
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
