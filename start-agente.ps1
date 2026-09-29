# Script de Inicialização - InsightUtil Agente
# Executa o agente de coleta de métricas (app/services/agenteV0.2.py)

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  InsightUtil - Agente de Coleta " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se está no diretório correto
if (-not (Test-Path "app\services\agenteV0.2.py")) {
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

# Sincronizar dependências (idempotente: pula o que já está instalado)
Write-Host "Verificando dependências..." -ForegroundColor Green
pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERRO: Falha ao instalar dependências" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Iniciando agente de coleta de métricas..." -ForegroundColor Green
Write-Host "Configuração: app\services\agente_config.json" -ForegroundColor Cyan
Write-Host ""
Write-Host "Pressione Ctrl+C para parar o agente" -ForegroundColor Yellow
Write-Host ""

# Iniciar agente
python app\services\agenteV0.2.py
