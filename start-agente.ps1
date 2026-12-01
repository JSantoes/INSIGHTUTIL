# Script de Inicializacao - InsightUtil Agente
# Executa o agente de coleta de metricas (pressione Ctrl+C para interromper)

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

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

# Localizar ou criar ambiente virtual (suporta venv e .venv)
$venvDir = $null
if (Test-Path "venv\Scripts\Activate.ps1") {
    $venvDir = "venv"
} elseif (Test-Path ".venv\Scripts\Activate.ps1") {
    $venvDir = ".venv"
} else {
    Write-Host (U "AVISO: Ambiente virtual n\u00E3o encontrado.") -ForegroundColor Yellow
    Write-Host "Criando ambiente virtual em 'venv'..." -ForegroundColor Yellow
    python -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERRO: Falha ao criar o ambiente virtual." -ForegroundColor Red
        exit $LASTEXITCODE
    }
    $venvDir = "venv"
}

# Ativar ambiente virtual
Write-Host "Ativando ambiente virtual ($venvDir)..." -ForegroundColor Green
& "$venvDir\Scripts\Activate.ps1"

$projectRoot = (Get-Location).Path
$pythonPath = Join-Path $projectRoot "$venvDir\Scripts\python.exe"
$agentPath = Join-Path $projectRoot "app\services\agenteV0.2.py"

Write-Host ""
Write-Host (U "Iniciando agente de coleta de m\u00E9tricas...") -ForegroundColor Green
Write-Host (U "Configura\u00E7\u00E3o: app\services\agente_config.json") -ForegroundColor Cyan
Write-Host ""
Write-Host "Pressione Ctrl+C para interromper o agente." -ForegroundColor Yellow
Write-Host ""

# Iniciar agente
& $pythonPath $agentPath
