# Script interativo para criacao de usuario Super Admin - InsightUtil
# Uso: .\create-admin.ps1

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

function U([string]$Text) {
    return [regex]::Replace($Text, '\\u([0-9A-Fa-f]{4})', {
        [char][Convert]::ToInt32($args[0].Groups[1].Value, 16)
    })
}

if (-not (Test-Path "scripts\create_admin.py")) {
    Write-Host (U "ERRO: Execute este script no diret\u00F3rio raiz do projeto INSIGHTUTIL.") -ForegroundColor Red
    exit 1
}

$pythonPath = $null
if (Test-Path "venv\Scripts\python.exe") {
    $pythonPath = "venv\Scripts\python.exe"
} elseif (Test-Path ".venv\Scripts\python.exe") {
    $pythonPath = ".venv\Scripts\python.exe"
} else {
    Write-Host (U "ERRO: Ambiente virtual (venv ou .venv) n\u00E3o encontrado.") -ForegroundColor Red
    exit 1
}

& $pythonPath "scripts\create_admin.py" @args
exit $LASTEXITCODE
