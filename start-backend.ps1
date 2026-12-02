# Script de Inicializacao - InsightUtil Backend
# Executa o servidor FastAPI com logs estruturados por data, servico e mensagem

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
Write-Host "  InsightUtil - Backend Server   " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se esta no diretorio correto
if (-not (Test-Path "app\main.py")) {
    Write-Host (U "ERRO: Execute este script no diret\u00F3rio raiz do projeto INSIGHTUTIL.") -ForegroundColor Red
    exit 1
}

$projectRoot = (Get-Location).Path
. (Join-Path $projectRoot "scripts\logging-helper.ps1")
$logCtx = Initialize-InsightUtilLogging -ProjectRoot $projectRoot -ServiceName "BACKEND"

Write-ServiceLogLine -LogCtx $logCtx -Message "Inicializando InsightUtil Backend Server..." -Color "Cyan"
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
$alembicPath = Join-Path $projectRoot "$venvDir\Scripts\alembic.exe"

# Sincronizar dependencias (idempotente)
Write-ServiceLogLine -LogCtx $logCtx -Message (U "Verificando depend\u00EAncias do requirements.txt...") -Color "Yellow"
$codePip = Invoke-LoggedNativeCommand -LogCtx $logCtx -Command { & $pythonPath -m pip install -r requirements.txt }
if ($codePip -ne 0) {
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "ERRO: N\u00E3o foi poss\u00EDvel instalar as depend\u00EAncias (c\u00F3digo $codePip).") -Color "Red"
    exit $codePip
}

# Aplicar migracoes do banco de dados (Alembic)
Write-ServiceLogLine -LogCtx $logCtx -Message (U "Aplicando migra\u00E7\u00F5es do banco de dados (Alembic)...") -Color "Yellow"
$codeAlembic = Invoke-LoggedNativeCommand -LogCtx $logCtx -Command { & $alembicPath upgrade head }
if ($codeAlembic -ne 0) {
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "ERRO: Falha ao aplicar as migra\u00E7\u00F5es do banco de dados (c\u00F3digo $codeAlembic).") -Color "Red"
    exit $codeAlembic
}
Write-ServiceLogLine -LogCtx $logCtx -Message (U "[OK] Migra\u00E7\u00F5es do banco aplicadas com sucesso!") -Color "Green"

Write-ServiceLogLine -LogCtx $logCtx -Message "Iniciando servidor FastAPI em http://localhost:8000 (Docs: http://localhost:8000/docs)" -Color "Cyan"
Write-Host "Pressione Ctrl+C para interromper o servidor." -ForegroundColor Yellow
Write-Host ""

# Iniciar servidor com captura de log em tempo real
$codeServer = Invoke-LoggedNativeCommand -LogCtx $logCtx -Command {
    & $pythonPath -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
}
if ($codeServer -ne 0) {
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "ERRO: Servidor FastAPI encerrado com c\u00F3digo $codeServer.") -Color "Red"
    exit $codeServer
}
