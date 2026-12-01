# ============================================================================
# Script para aplicar migracoes Alembic
# Uso: .\run_alembic.ps1 [upgrade|downgrade|current|history]
# ============================================================================

param(
    [string]$Command = "upgrade head"
)

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

function U([string]$Text) {
    return [regex]::Replace($Text, '\\u([0-9A-Fa-f]{4})', {
        [char][Convert]::ToInt32($args[0].Groups[1].Value, 16)
    })
}

# Definir politica de execucao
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
    Write-Host (U "[ERRO] Diret\u00F3rio 'alembic' n\u00E3o encontrado!") -ForegroundColor $ErrorColor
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
    Write-Host (U "[ERRO] Ambiente virtual n\u00E3o encontrado!") -ForegroundColor $ErrorColor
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

# Verificar se o Alembic esta instalado
Write-Host (U "Verificando instala\u00E7\u00E3o do Alembic...") -ForegroundColor $InfoColor
alembic --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host (U "[AVISO] Alembic n\u00E3o est\u00E1 instalado. Instalando...") -ForegroundColor "Yellow"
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
        Write-Host (U "[OK] Migra\u00E7\u00F5es aplicadas com sucesso!") -ForegroundColor $SuccessColor
        Write-Host "[OK] Banco de dados atualizado!" -ForegroundColor $SuccessColor
        exit 0
    } else {
        Write-Host ""
        Write-Host (U "[ERRO] Falha ao aplicar migra\u00E7\u00F5es.") -ForegroundColor $ErrorColor
        exit 1
    }
}
catch {
    Write-Host ""
    Write-Host "[ERRO] $_" -ForegroundColor $ErrorColor
    exit 1
}
