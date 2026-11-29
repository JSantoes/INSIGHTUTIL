# ============================================================================
# Script para aplicar migrações Alembic
# Uso: .\run_alembic.ps1 [upgrade|downgrade|current|history]
# ============================================================================

param(
    [string]$Command = "upgrade head"
)

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

# Definir política de execução
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -ErrorAction SilentlyContinue

# Cores para output
$SuccessColor = "Green"
$ErrorColor = "Red"
$InfoColor = "Cyan"

Write-Host "`n========================================" -ForegroundColor $InfoColor
Write-Host "  InsightUtil - Alembic Migration Tool" -ForegroundColor $InfoColor
Write-Host "========================================`n" -ForegroundColor $InfoColor

# Verificar se estamos na raiz do projeto
if (-Not (Test-Path ".\alembic" -PathType Container)) {
    Write-Host "[ERRO] Diretório 'alembic' não encontrado!" -ForegroundColor $ErrorColor
    Write-Host "Certifique-se de estar na raiz do projeto (INSIGHTUTIL)." -ForegroundColor $ErrorColor
    exit 1
}

# Localizar ambiente virtual (suporta .venv e venv)
$venvDir = $null
if (Test-Path ".\venv\Scripts\Activate.ps1") {
    $venvDir = "venv"
} elseif (Test-Path ".\.venv\Scripts\Activate.ps1") {
    $venvDir = ".venv"
} else {
    Write-Host "[ERRO] Ambiente virtual não encontrado!" -ForegroundColor $ErrorColor
    Write-Host "Execute 'python -m venv venv' para criar o ambiente virtual." -ForegroundColor $ErrorColor
    exit 1
}

# Ativar o ambiente virtual
Write-Host "Ativando ambiente virtual ($venvDir)..." -ForegroundColor $InfoColor
& ".\$venvDir\Scripts\Activate.ps1"

if (-not $?) {
    Write-Host "[ERRO] Falha ao ativar o ambiente virtual!" -ForegroundColor $ErrorColor
    exit 1
}

# Verificar se o Alembic está instalado
Write-Host "Verificando instalação do Alembic..." -ForegroundColor $InfoColor
alembic --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[AVISO] Alembic não está instalado. Instalando..." -ForegroundColor "Yellow"
    pip install alembic --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERRO] Falha ao instalar o Alembic!" -ForegroundColor $ErrorColor
        exit 1
    }
}

# Executar comando Alembic
Write-Host "Executando: alembic $Command" -ForegroundColor $InfoColor
Write-Host ""

try {
    Invoke-Expression "alembic $Command"
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "[OK] Migrações aplicadas com sucesso!" -ForegroundColor $SuccessColor
        Write-Host "[OK] Banco de dados atualizado!" -ForegroundColor $SuccessColor
        exit 0
    } else {
        Write-Host ""
        Write-Host "[ERRO] Falha ao aplicar migrações." -ForegroundColor $ErrorColor
        exit 1
    }
}
catch {
    Write-Host ""
    Write-Host "[ERRO] $_" -ForegroundColor $ErrorColor
    exit 1
}
