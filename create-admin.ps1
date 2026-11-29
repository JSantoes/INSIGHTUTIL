# Script interativo para criação de usuário Super Admin - InsightUtil
# Uso: .\create-admin.ps1

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

if (-not (Test-Path "scripts\create_admin.py")) {
    Write-Host "ERRO: Execute este script no diretório raiz do projeto INSIGHTUTIL." -ForegroundColor Red
    exit 1
}

$pythonPath = $null
if (Test-Path "venv\Scripts\python.exe") {
    $pythonPath = "venv\Scripts\python.exe"
} elseif (Test-Path ".venv\Scripts\python.exe") {
    $pythonPath = ".venv\Scripts\python.exe"
} else {
    Write-Host "ERRO: Ambiente virtual (venv ou .venv) não encontrado." -ForegroundColor Red
    exit 1
}

& $pythonPath "scripts\create_admin.py" @args
exit $LASTEXITCODE
