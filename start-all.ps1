# Script de Inicialização Completa - InsightUtil
# Inicia Backend (com Agente) e Frontend em janelas separadas

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  InsightUtil - Inicialização Completa   " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se está no diretório correto
if (-not (Test-Path "app\main.py") -or -not (Test-Path "package.json")) {
    Write-Host "ERRO: Execute este script no diretório raiz do projeto INSIGHTUTIL" -ForegroundColor Red
    exit 1
}

Write-Host "Iniciando o Backend (FastAPI + Agente) e o Frontend (Vite) em janelas separadas..." -ForegroundColor Yellow
Write-Host ""

# Iniciar Backend em nova janela
Write-Host "Iniciando Backend..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "start-backend.ps1"

# Aguardar inicialização do backend
Write-Host "Aguardando backend iniciar..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

# Iniciar Frontend em nova janela
Write-Host "Iniciando Frontend..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "start-frontend.ps1"

# Aguardar 2 segundos (backend precisa estar no ar para o agente registrar o host)
Write-Host "Aguardando serviços iniciarem..." -ForegroundColor Yellow
Start-Sleep -Seconds 2

# Iniciar Agente em nova janela
Write-Host "Iniciando Agente de coleta de métricas..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "start-agente.ps1"

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "  Aplicação Iniciada com Sucesso!        " -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Backend:  http://localhost:8000" -ForegroundColor Cyan
Write-Host "Docs API: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Cyan
Write-Host "Agente:   coleta de métricas a cada 2s (via WebSocket)" -ForegroundColor Cyan
Write-Host ""
Write-Host "Acesse http://localhost:3000 no seu navegador." -ForegroundColor Yellow
Write-Host "Para parar os servidores, feche as janelas do PowerShell." -ForegroundColor Yellow
