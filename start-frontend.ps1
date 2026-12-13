# Script de Inicializacao - InsightUtil Frontend
# Executa o servidor Vite com logs estruturados por data, servico e mensagem

[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

function U([string]$Text) {
    return [regex]::Replace($Text, '\\u([0-9A-Fa-f]{4})', {
        [char][Convert]::ToInt32($args[0].Groups[1].Value, 16)
    })
}

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  InsightUtil - Frontend Server  " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se esta no diretorio correto
if (-not (Test-Path "package.json")) {
    Write-Host (U "ERRO: Execute este script no diret\u00F3rio raiz do projeto INSIGHTUTIL.") -ForegroundColor Red
    exit 1
}

$projectRoot = (Get-Location).Path
. (Join-Path $projectRoot "scripts\logging-helper.ps1")
$logCtx = Initialize-InsightUtilLogging -ProjectRoot $projectRoot -ServiceName "FRONTEND"

Write-ServiceLogLine -LogCtx $logCtx -Message "Inicializando InsightUtil Frontend Server (Vite)..." -Color "Cyan"
Write-ServiceLogLine -LogCtx $logCtx -Message ("Arquivo de log: " + $logCtx.ServiceLogPath) -Color "DarkGray"

# Verificar se node_modules existe
if (-not (Test-Path "node_modules")) {
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "AVISO: node_modules n\u00E3o encontrado. Instalando depend\u00EAncias...") -Color "Yellow"
    $codeNpm = Invoke-LoggedNativeCommand -LogCtx $logCtx -Command { npm install }
    if ($codeNpm -ne 0) {
        Write-ServiceLogLine -LogCtx $logCtx -Message (U "ERRO: Falha ao instalar depend\u00EAncias do frontend (c\u00F3digo $codeNpm).") -Color "Red"
        exit $codeNpm
    }
}

Write-ServiceLogLine -LogCtx $logCtx -Message "Iniciando servidor Vite em http://localhost:3000" -Color "Cyan"
Write-Host "Pressione Ctrl+C para interromper o servidor." -ForegroundColor Yellow
Write-Host ""

# Iniciar servidor com captura de log em tempo real
$codeVite = Invoke-LoggedNativeCommand -LogCtx $logCtx -Command { npm run dev }
if ($codeVite -ne 0) {
    Write-ServiceLogLine -LogCtx $logCtx -Message (U "ERRO: Servidor Vite encerrado com c\u00F3digo $codeVite.") -Color "Red"
    exit $codeVite
}
