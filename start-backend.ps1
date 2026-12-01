# Script de Inicializacao - InsightUtil Backend
# Executa o servidor FastAPI (pressione Ctrl+C para interromper)

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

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

# Localizar ou criar ambiente virtual (suporta venv e .venv)
$venvDir = $null
if (Test-Path "venv\Scripts\Activate.ps1") {
    $venvDir = "venv"
} elseif (Test-Path ".venv\Scripts\Activate.ps1") {
    $venvDir = ".venv"
} else {
    Write-Host (U "AVISO: Ambiente virtual n\u00E3o encontrado.") -ForegroundColor Yellow
    Write-Host "Criando ambiente virtual em 'venv'..." -ForegroundColor Yellow
    python -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERRO: Falha ao criar o ambiente virtual." -ForegroundColor Red
        exit $LASTEXITCODE
    }
    $venvDir = "venv"
}

# Ativar ambiente virtual
Write-Host "Ativando ambiente virtual ($venvDir)..." -ForegroundColor Green
& "$venvDir\Scripts\Activate.ps1"

$projectRoot = (Get-Location).Path
$pythonPath = Join-Path $projectRoot "$venvDir\Scripts\python.exe"
$alembicPath = Join-Path $projectRoot "$venvDir\Scripts\alembic.exe"

# Sincronizar dependencias (idempotente: pula o que ja esta instalado)
Write-Host (U "Verificando depend\u00EAncias...") -ForegroundColor Green
Write-Host (U "Instalando/verificando depend\u00EAncias do requirements.txt...") -ForegroundColor Yellow
& $pythonPath -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host (U "ERRO: N\u00E3o foi poss\u00EDvel instalar as depend\u00EAncias.") -ForegroundColor Red
    exit $LASTEXITCODE
}

# Aplicar migracoes do banco de dados (Alembic)
Write-Host ""
Write-Host (U "Aplicando migra\u00E7\u00F5es do banco de dados (Alembic)...") -ForegroundColor Yellow
& $alembicPath upgrade head
if ($LASTEXITCODE -ne 0) {
    Write-Host (U "ERRO: Falha ao aplicar as migra\u00E7\u00F5es do banco de dados.") -ForegroundColor Red
    exit $LASTEXITCODE
}
Write-Host (U "[OK] Migra\u00E7\u00F5es do banco aplicadas com sucesso!") -ForegroundColor Green

Write-Host ""
Write-Host "Iniciando servidor FastAPI..." -ForegroundColor Green
Write-Host "URL:          http://localhost:8000" -ForegroundColor Cyan
Write-Host (U "Documenta\u00E7\u00E3o: http://localhost:8000/docs") -ForegroundColor Cyan
Write-Host ""
Write-Host "Pressione Ctrl+C para interromper o servidor." -ForegroundColor Yellow
Write-Host ""

# Iniciar servidor
& $pythonPath -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
