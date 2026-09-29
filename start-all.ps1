# Script de Inicialização Completa - InsightUtil
# Inicia Backend, Frontend e Agente em paralelo

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  InsightUtil - Inicialização Completa   " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se está no diretório correto
if (-not (Test-Path "app\main.py") -or -not (Test-Path "package.json")) {
    Write-Host "ERRO: Execute este script no diretório raiz do projeto INSIGHTUTIL" -ForegroundColor Red
    exit 1
}

Write-Host "Este script irá iniciar o Backend, o Frontend e o Agente em janelas separadas." -ForegroundColor Yellow
Write-Host ""
Write-Host "Pressione qualquer tecla para continuar..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Iniciar Backend em nova janela
Write-Host ""
Write-Host "Iniciando Backend..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "start-backend.ps1"

# Aguardar 3 segundos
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
Write-Host "==================================" -ForegroundColor Green
Write-Host "  Aplicação Iniciada com Sucesso! " -ForegroundColor Green
Write-Host "==================================" -ForegroundColor Green
Write-Host ""
Write-Host "Backend:  http://localhost:8000" -ForegroundColor Cyan
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Cyan
Write-Host "Agente:   coleta de métricas a cada 2s (via WebSocket)" -ForegroundColor Cyan
Write-Host ""
Write-Host "Acesse http://localhost:3000 no seu navegador" -ForegroundColor Yellow
Write-Host ""
Write-Host "Para parar os servidores, feche as janelas do PowerShell" -ForegroundColor Yellow
Write-Host ""
Write-Host "Pressione qualquer tecla para fechar esta janela..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
