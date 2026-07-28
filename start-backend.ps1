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

# Verificar dependências
Write-Host "Verificando dependências..." -ForegroundColor Green
$packages = pip list
if (-not ($packages -match "fastapi")) {
    Write-Host "Instalando dependências..." -ForegroundColor Yellow
    pip install -r requirements.txt
}

Write-Host ""
Write-Host "Iniciando servidor FastAPI..." -ForegroundColor Green
Write-Host "URL: http://localhost:8000" -ForegroundColor Cyan
Write-Host "Documentação: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Pressione Ctrl+C para parar o servidor" -ForegroundColor Yellow
Write-Host ""

# Iniciar servidor
# Bind em 0.0.0.0 garante que o backend seja alcançável tanto via
# localhost/127.0.0.1 (proxy do Vite e agente local) quanto via IP da LAN
# (agentes remotos). Antes estava preso a um IP de LAN específico, o que
# impedia o proxy do Vite (localhost:8000) de acessar a API.
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
