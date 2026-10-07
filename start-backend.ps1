# Script de Inicialização - InsightUtil Backend
# Executa o servidor FastAPI

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  InsightUtil - Backend Server   " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se está no diretório correto
if (-not (Test-Path "app\main.py")) {
    Write-Host "ERRO: Execute este script no diretório raiz do projeto INSIGHTUTIL" -ForegroundColor Red
    exit 1
}

# Verificar se o ambiente virtual existe
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "AVISO: Ambiente virtual não encontrado" -ForegroundColor Yellow
    Write-Host "Criando ambiente virtual..." -ForegroundColor Yellow
    python -m venv venv
}

# Ativar ambiente virtual
Write-Host "Ativando ambiente virtual..." -ForegroundColor Green
& "venv\Scripts\Activate.ps1"

$projectRoot = (Get-Location).Path
$pythonPath = Join-Path $projectRoot "venv\Scripts\python.exe"

# Verificar dependências
Write-Host "Verificando dependências..." -ForegroundColor Green
Write-Host "Instalando/verificando dependências do requirements.txt..." -ForegroundColor Yellow
& $pythonPath -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERRO: Não foi possível instalar as dependências." -ForegroundColor Red
    exit $LASTEXITCODE
}

$agentPath = Join-Path $projectRoot "app\services\agenteV0.2.py"
$agentCommand = "& '$pythonPath' '$agentPath'"

Write-Host "Iniciando agente em uma nova janela..." -ForegroundColor Green
Start-Process -FilePath "powershell.exe" `
    -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $agentCommand) `
    -WorkingDirectory $projectRoot

Write-Host ""
Write-Host "Iniciando servidor FastAPI..." -ForegroundColor Green
Write-Host "URL: http://localhost:8000" -ForegroundColor Cyan
Write-Host "Documentação: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Pressione Ctrl+C para parar o servidor" -ForegroundColor Yellow
Write-Host ""

# Iniciar servidor
& $pythonPath -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
