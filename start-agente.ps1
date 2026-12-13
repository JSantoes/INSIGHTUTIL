# Script de Inicializacao - InsightUtil Agente
# Executa o agente de coleta com logs estruturados por data, servico e mensagem

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"

function U([string]$Text) {
    return [regex]::Replace($Text, '\\u([0-9A-Fa-f]{4})', {
        [char][Convert]::ToInt32($args[0].Groups[1].Value, 16)
    })
}

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  InsightUtil - Agente de Coleta " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se esta no diretorio correto
if (-not (Test-Path "app\services\agenteV0.2.py")) {
    Write-Host (U "ERRO: Execute este script no diret\u00F3rio raiz do projeto INSIGHTUTIL.") -ForegroundColor Red
    exit 1
}

$projectRoot = (Get-Location).Path
. (Join-Path $projectRoot "scripts\logging-helper.ps1")
$logCtx = Initialize-InsightUtilLogging -ProjectRoot $projectRoot -ServiceName "AGENTE"

Write-ServiceLogLine -LogCtx $logCtx -Message "Inicializando InsightUtil Agente de Coleta..." -Color "Cyan"
Write-ServiceLogLine -LogCtx $logCtx -Message ("Arquivo de log: " + $logCtx.ServiceLogPath) -Color "DarkGray"

# Localizar ou criar ambiente virtual (suporta venv e .venv)
$venvDir = $null
if (Test-Path "venv\Scripts\Activate.ps1") {
    $venvDir = "venv"
} elseif (Test-Path ".venv\Scripts\Activate.ps1") {
    $venvDir = ".venv"
} else {
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "AVISO: Ambiente virtual n\u00E3o encontrado. Criando em 'venv'...") -Color "Yellow"
    $codeVenv = Invoke-LoggedNativeCommand -LogCtx $logCtx -Command { python -m venv venv }
    if ($codeVenv -ne 0) {
        Write-ServiceLogLine -LogCtx $logCtx -Message "ERRO: Falha ao criar o ambiente virtual." -Color "Red"
        exit $codeVenv
    }
    $venvDir = "venv"
}

Write-ServiceLogLine -LogCtx $logCtx -Message "Ativando ambiente virtual ($venvDir)..." -Color "Green"
& "$venvDir\Scripts\Activate.ps1"

$pythonPath = Join-Path $projectRoot "$venvDir\Scripts\python.exe"
$agentPath = Join-Path $projectRoot "app\services\agenteV0.2.py"

Write-ServiceLogLine -LogCtx $logCtx -Message (U "Iniciando coleta de m\u00E9tricas (app\services\agenteV0.2.py)...") -Color "Green"
Write-Host "Pressione Ctrl+C para interromper o agente." -ForegroundColor Yellow
Write-Host ""

# Iniciar agente com captura de log em tempo real
$codeAgent = Invoke-LoggedNativeCommand -LogCtx $logCtx -Command { & $pythonPath $agentPath }
if ($codeAgent -ne 0) {
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "ERRO: Agente encerrado com c\u00F3digo $codeAgent.") -Color "Red"
    exit $codeAgent
}
