# ============================================================================
# Script para aplicar migrações Alembic
# Uso: .\run_alembic.ps1 [upgrade|downgrade|current|history]
# ============================================================================

param(
    [string]$Command = "upgrade head"
)

# Definir política de execução
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -ErrorAction SilentlyContinue

# Cores para output
$SuccessColor = "Green"
$ErrorColor = "Red"
$InfoColor = "Cyan"

Write-Host "`n========================================" -ForegroundColor $InfoColor
Write-Host "InsightUtil - Alembic Migration Tool" -ForegroundColor $InfoColor
Write-Host "========================================`n" -ForegroundColor $InfoColor

# Verificar se estamos na raiz do projeto
if (-Not (Test-Path ".\alembic" -PathType Container)) {
    Write-Host "❌ Erro: Diretório 'alembic' não encontrado!" -ForegroundColor $ErrorColor
    Write-Host "Certifique-se de estar na raiz do projeto (INSIGHTUTIL)" -ForegroundColor $ErrorColor
    exit 1
}

# Verificar se o venv existe
if (-Not (Test-Path ".\.venv" -PathType Container)) {
    Write-Host "❌ Erro: Ambiente virtual não encontrado!" -ForegroundColor $ErrorColor
    Write-Host "Execute 'python -m venv .venv' para criar o ambiente virtual" -ForegroundColor $ErrorColor
    exit 1
}

# Ativar o ambiente virtual
Write-Host "📦 Ativando ambiente virtual..." -ForegroundColor $InfoColor
& ".\.venv\Scripts\Activate.ps1"

if (-not $?) {
    Write-Host "❌ Erro ao ativar o ambiente virtual!" -ForegroundColor Red
    exit 1
}

# Verificar se o Alembic está instalado
Write-Host "🔍 Verificando instalação do Alembic..." -ForegroundColor $InfoColor
alembic --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  Alembic não está instalado. Instalando..." -ForegroundColor "Yellow"
    pip install alembic --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Erro ao instalar Alembic!" -ForegroundColor $ErrorColor
        exit 1
    }
}

# Executar comando Alembic
Write-Host "🚀 Executando: alembic $Command" -ForegroundColor $InfoColor
Write-Host ""

try {
    # Usar Invoke-Expression para passar os argumentos corretamente
    Invoke-Expression "alembic $Command"
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "✅ Migrações aplicadas com sucesso!" -ForegroundColor $SuccessColor
        Write-Host "✅ Banco de dados atualizado!" -ForegroundColor $SuccessColor
        exit 0
    } else {
        Write-Host ""
        Write-Host "❌ Erro ao aplicar migrações" -ForegroundColor $ErrorColor
        exit 1
    }
}
catch {
    Write-Host ""
    Write-Host "❌ Erro: $_" -ForegroundColor $ErrorColor
    exit 1
}
