# Script de Inicialização - InsightUtil Frontend
# Executa o servidor Vite

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  InsightUtil - Frontend Server  " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se está no diretório correto
if (-not (Test-Path "package.json")) {
    Write-Host "ERRO: Execute este script no diretório raiz do projeto INSIGHTUTIL" -ForegroundColor Red
    exit 1
}

# Verificar se node_modules existe
if (-not (Test-Path "node_modules")) {
    Write-Host "AVISO: node_modules não encontrado" -ForegroundColor Yellow
    Write-Host "Instalando dependências..." -ForegroundColor Yellow
    npm install
}

Write-Host ""
Write-Host "Iniciando servidor Vite..." -ForegroundColor Green
Write-Host "URL: http://localhost:3000" -ForegroundColor Cyan
Write-Host ""
Write-Host "Pressione Ctrl+C para parar o servidor" -ForegroundColor Yellow
Write-Host ""

# Iniciar servidor
npm run dev
