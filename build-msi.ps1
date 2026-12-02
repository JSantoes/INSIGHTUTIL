# Script para gerar os instaladores Windows MSI do InsightUtil:
#   1) installers\output\InsightUtil-Agente.msi
#   2) installers\output\InsightUtil-Setup.msi

$ErrorActionPreference = "Stop"

try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
} catch {}

function U([string]$s) {
    return [regex]::Replace($s, '\\u([0-9a-fA-F]{4})', {
        param($m)
        [char][Convert]::ToInt32($m.Groups[1].Value, 16)
    })
}

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host (U "  InsightUtil - Gera\u00e7\u00e3o de Instaladores MSI") -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

$pythonExe = Join-Path $projectRoot "venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host (U "Erro: ambiente virtual 'venv' n\u00e3o encontrado.") -ForegroundColor Red
    exit 1
}

# 1. Build do frontend Vue (dist/)
Write-Host (U "[1/4] Compilando frontend Vue (npm run build)...") -ForegroundColor Yellow
npm run build
if ($LASTEXITCODE -ne 0) {
    Write-Host (U "Erro ao compilar o frontend.") -ForegroundColor Red
    exit $LASTEXITCODE
}

# 2. Gerar icone Windows (.ico)
Write-Host (U "[2/4] Gerando \u00edcone Windows (.ico)...") -ForegroundColor Yellow
& $pythonExe "packaging\generate_icon.py"
if ($LASTEXITCODE -ne 0) {
    Write-Host (U "Erro ao gerar o \u00edcone.") -ForegroundColor Red
    exit $LASTEXITCODE
}

# 3. Gerar InsightUtil-Agente.msi
Write-Host (U "[3/4] Gerando InsightUtil-Agente.msi...") -ForegroundColor Yellow
& $pythonExe "packaging\setup_agent_msi.py" bdist_msi
if ($LASTEXITCODE -ne 0) {
    Write-Host (U "Erro ao gerar InsightUtil-Agente.msi.") -ForegroundColor Red
    exit $LASTEXITCODE
}

# 4. Gerar InsightUtil-Setup.msi (embute dist/, alembic/ e InsightUtil-Agente.msi)
Write-Host (U "[4/4] Gerando InsightUtil-Setup.msi...") -ForegroundColor Yellow
& $pythonExe "packaging\setup_server_msi.py" bdist_msi
if ($LASTEXITCODE -ne 0) {
    Write-Host (U "Erro ao gerar InsightUtil-Setup.msi.") -ForegroundColor Red
    exit $LASTEXITCODE
}

# Limpa pastas temporarias *.egg-info geradas pelo setuptools/cx_Freeze na raiz
Get-ChildItem -Path $projectRoot -Directory -Filter "*.egg-info" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "==============================================" -ForegroundColor Green
Write-Host (U "  Instaladores MSI gerados com sucesso!") -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Green
Get-ChildItem -Path (Join-Path $projectRoot "installers\output") -Filter "*.msi" | ForEach-Object {
    $mb = [Math]::Round($_.Length / 1MB, 2)
    Write-Host ("  - " + $_.FullName + " (" + $mb + " MB)") -ForegroundColor Cyan
}
