# Script para gerar e exportar os instaladores Windows MSI do InsightUtil:
#   1) InsightUtil-Agente.msi  (Agente de telemetria em tempo real)
#   2) InsightUtil-Setup.msi   (Instancia completa: API + Painel + Assistente)
#
# Exemplos de uso:
#   .\build-msi.ps1
#   .\build-msi.ps1 -ServerUrl "https://insightutil.onrender.com" -BootstrapKey "CHAVE_DO_ORACULO"
#   .\build-msi.ps1 -ServerUrl "https://insightutil.onrender.com" -SelectFolder
#   .\build-msi.ps1 -OutputDir "D:\Compartilhado\InsightUtil" -OpenFolder
#   .\build-msi.ps1 -SkipBuild -InstallSetup

param(
    [string]$OutputDir = "",
    [switch]$SelectFolder,
    [string]$ServerUrl = "",
    [string]$BootstrapKey = "",
    [string]$OracleIngestKey = "",
    [switch]$UseEnvOracleKey,
    [switch]$SkipBuild,
    [switch]$InstallSetup,
    [switch]$InstallAgent,
    [switch]$OpenFolder
)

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

function Select-DestinationFolder([string]$initialPath) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $dialog = New-Object System.Windows.Forms.FolderBrowserDialog
        $dialog.Description = U "Selecione a pasta de destino para salvar os instaladores MSI do InsightUtil"
        $dialog.ShowNewFolderButton = $true
        if ($initialPath -and (Test-Path $initialPath)) {
            $dialog.SelectedPath = $initialPath
        }
        $res = $dialog.ShowDialog()
        if ($res -eq [System.Windows.Forms.DialogResult]::OK -and $dialog.SelectedPath) {
            return $dialog.SelectedPath
        }
    } catch {
        Write-Host (U "Aviso: n\u00e3o foi poss\u00edvel abrir o seletor gr\u00e1fico de pastas; usando pasta padr\u00e3o.") -ForegroundColor Yellow
    }
    return $initialPath
}

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

function Read-DotEnvValue([string]$envFile, [string]$targetKey) {
    if (-not (Test-Path $envFile)) { return "" }
    foreach ($line in (Get-Content -Path $envFile -ErrorAction SilentlyContinue)) {
        $clean = $line.Trim()
        if (-not $clean -or $clean.StartsWith("#") -or -not $clean.Contains("=")) { continue }
        $parts = $clean.Split("=", 2)
        if ($parts[0].Trim() -eq $targetKey) {
            return $parts[1].Trim().Trim('"').Trim("'")
        }
    }
    return ""
}

# Se -BootstrapKey nao foi informado, tenta ORACLE_INSTALLER_KEY no .env (e AGENT_BOOTSTRAP_KEY se -UseEnvOracleKey)
$dotEnvPath = Join-Path $projectRoot ".env"
if ([string]::IsNullOrWhiteSpace($BootstrapKey)) {
    $envOracleKey = Read-DotEnvValue $dotEnvPath "ORACLE_INSTALLER_KEY"
    if (-not [string]::IsNullOrWhiteSpace($envOracleKey)) {
        $BootstrapKey = $envOracleKey
    } elseif ($UseEnvOracleKey) {
        $BootstrapKey = Read-DotEnvValue $dotEnvPath "AGENT_BOOTSTRAP_KEY"
    }
}

# Define pasta de destino fora do repositorio (Downloads\InsightUtil-MSIs por padrao)
$defaultDownloads = Join-Path ([Environment]::GetFolderPath("UserProfile")) "Downloads\InsightUtil-MSIs"
if ([string]::IsNullOrWhiteSpace($OutputDir)) {
    $OutputDir = $defaultDownloads
}
if ($SelectFolder) {
    $OutputDir = Select-DestinationFolder $OutputDir
}

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host (U "  InsightUtil - Gera\u00e7\u00e3o e Exporta\u00e7\u00e3o de MSIs") -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host ("  Pasta de destino: " + $OutputDir) -ForegroundColor Gray
if (-not [string]::IsNullOrWhiteSpace($ServerUrl)) {
    $ServerUrl = $ServerUrl.Trim().TrimEnd("/")
    Write-Host ((U "  Servidor/Or\u00e1culo pr\u00e9-configurado: ") + $ServerUrl) -ForegroundColor Cyan
}
if (-not [string]::IsNullOrWhiteSpace($BootstrapKey)) {
    $keyPrefix = if ($BootstrapKey.Length -gt 10) { $BootstrapKey.Substring(0, 10) + "..." } else { "***" }
    Write-Host ((U "  Chave pr\u00e9-embutida no MSI: ") + $keyPrefix + (U " (v\u00ednculo autom\u00e1tico ativo)")) -ForegroundColor Green
} else {
    Write-Host (U "  Chave pr\u00e9-embutida no MSI: N\u00e3o (opcional; usu\u00e1rio informa sua chave no Agente. Use -BootstrapKey se quiser pr\u00e9-preencher)") -ForegroundColor Gray
}
Write-Host ""

$pythonExe = Join-Path $projectRoot "venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    $pythonExe = Join-Path $projectRoot ".venv\Scripts\python.exe"
}

$repoOutputDir = Join-Path $projectRoot "installers\output"
$defaultConfigPath = Join-Path $projectRoot "packaging\default_config.json"

if (-not $SkipBuild) {
    if (-not (Test-Path $pythonExe)) {
        Write-Host (U "Erro: ambiente virtual 'venv' ou '.venv' n\u00e3o encontrado.") -ForegroundColor Red
        exit 1
    }

    # Gera packaging\default_config.json temporario se -ServerUrl ou -BootstrapKey foi informado
    $createdDefaultConfig = $false
    try {
        if (-not [string]::IsNullOrWhiteSpace($ServerUrl) -or -not [string]::IsNullOrWhiteSpace($BootstrapKey)) {
            $cfgObj = @{
                server_url = $ServerUrl
                central_oracle_url = $ServerUrl
                bootstrap_key = $BootstrapKey.Trim()
                oracle_ingest_key = $OracleIngestKey.Trim()
            }
            $cfgJson = $cfgObj | ConvertTo-Json -Depth 3
            [System.IO.File]::WriteAllText($defaultConfigPath, $cfgJson, (New-Object System.Text.UTF8Encoding($false)))
            $createdDefaultConfig = $true
            Write-Host (U "[0/5] Configura\u00e7\u00e3o embutida (default_config.json) preparada para os MSIs.") -ForegroundColor Yellow
        }

        # 0b. Limpa artefatos de build anteriores para nunca empacotar binarios antigos
        foreach ($staleDir in @((Join-Path $projectRoot "installers\build"), (Join-Path $projectRoot "build"))) {
            if (Test-Path $staleDir) {
                Remove-Item -Path $staleDir -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
        if (Test-Path $repoOutputDir) {
            Get-ChildItem -Path $repoOutputDir -Filter "*.msi" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
        }

        # 1. Build do frontend Vue (dist/)
        Write-Host (U "[1/5] Compilando frontend Vue (npm run build)...") -ForegroundColor Yellow
        npm run build
        if ($LASTEXITCODE -ne 0) {
            Write-Host (U "Erro ao compilar o frontend.") -ForegroundColor Red
            exit $LASTEXITCODE
        }

        # 2. Gerar icone Windows (.ico)
        Write-Host (U "[2/5] Gerando \u00edcone Windows (.ico)...") -ForegroundColor Yellow
        & $pythonExe "packaging\generate_icon.py"
        if ($LASTEXITCODE -ne 0) {
            Write-Host (U "Erro ao gerar o \u00edcone.") -ForegroundColor Red
            exit $LASTEXITCODE
        }

        function Clear-MsiTempDirs {
            $tmpBuild = Join-Path $projectRoot "build"
            if (Test-Path $tmpBuild) {
                Remove-Item -Path $tmpBuild -Recurse -Force -ErrorAction SilentlyContinue
            }
            Get-ChildItem -Path $projectRoot -Filter "*.cab" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
        }

        function Invoke-CxFreezeMsi([string]$setupScript, [string]$label) {
            for ($attempt = 1; $attempt -le 2; $attempt++) {
                Clear-MsiTempDirs
                & $pythonExe $setupScript bdist_msi
                if ($LASTEXITCODE -eq 0) {
                    return
                }
                if ($attempt -lt 2) {
                    Write-Host ((U "  [Aviso] Falha transit\u00f3ria ao empacotar ") + $label + (U " (tentativa ") + $attempt + "/2). Limpando tempor\u00e1rios e tentando novamente...") -ForegroundColor Yellow
                    Start-Sleep -Seconds 2
                } else {
                    Write-Host ((U "Erro ao gerar ") + $label + ".") -ForegroundColor Red
                    exit $LASTEXITCODE
                }
            }
        }

        # 3. Gerar InsightUtil-Agente.msi
        Write-Host (U "[3/5] Gerando InsightUtil-Agente.msi...") -ForegroundColor Yellow
        Invoke-CxFreezeMsi "packaging\setup_agent_msi.py" "InsightUtil-Agente.msi"

        # 4. Gerar InsightUtil-Setup.msi (embute dist/, alembic/, InsightUtil-Agente.msi e default_config.json)
        Write-Host (U "[4/5] Gerando InsightUtil-Setup.msi...") -ForegroundColor Yellow
        Invoke-CxFreezeMsi "packaging\setup_server_msi.py" "InsightUtil-Setup.msi"
    } finally {
        if ($createdDefaultConfig -and (Test-Path $defaultConfigPath)) {
            Remove-Item -Path $defaultConfigPath -Force -ErrorAction SilentlyContinue
        }
        $tmpBuild = Join-Path $projectRoot "build"
        if (Test-Path $tmpBuild) {
            Remove-Item -Path $tmpBuild -Recurse -Force -ErrorAction SilentlyContinue
        }
        # Limpa pastas temporarias *.egg-info geradas pelo setuptools/cx_Freeze na raiz
        Get-ChildItem -Path $projectRoot -Directory -Filter "*.egg-info" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    }
} else {
    Write-Host (U "[SkipBuild] Pulando compila\u00e7\u00e3o e exportando MSIs existentes...") -ForegroundColor Yellow
}

# 5. Exportar MSIs, SHA256SUMS.txt e LEIA-ME-INSTALACAO.txt para a pasta escolhida (Downloads)
Write-Host (U "[5/5] Exportando pacote compartilh\u00e1vel para a pasta de destino...") -ForegroundColor Yellow

$msiFiles = @(Get-ChildItem -Path $repoOutputDir -Filter "*.msi" -ErrorAction SilentlyContinue)
if ($msiFiles.Count -eq 0) {
    Write-Host (U "Erro: nenhum arquivo .msi encontrado em installers\output.") -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
}

$hashLines = @()
$hashLines += "# InsightUtil - Hashes SHA-256 dos Instaladores Windows (.msi)"
$hashLines += ("# Gerado em: " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss"))
if (-not [string]::IsNullOrWhiteSpace($ServerUrl)) {
    $hashLines += ("# Servidor/Oraculo pre-configurado: " + $ServerUrl)
}
$hashLines += ""

foreach ($f in $msiFiles) {
    $destPath = Join-Path $OutputDir $f.Name
    Copy-Item -Path $f.FullName -Destination $destPath -Force
    $sha = (Get-FileHash -Path $destPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $mb = [Math]::Round($f.Length / 1MB, 2)
    $hashLines += ($sha + "  " + $f.Name + "  (" + $mb + " MB)")
}

$shaFile = Join-Path $OutputDir "SHA256SUMS.txt"
[System.IO.File]::WriteAllLines($shaFile, $hashLines, (New-Object System.Text.UTF8Encoding($false)))

$urlGuia = if (-not [string]::IsNullOrWhiteSpace($ServerUrl)) { $ServerUrl } else { "https://SUA-INSTANCIA.onrender.com" }
$readmeLines = @(
    "============================================================",
    "  InsightUtil - Pacote de Instaladores Windows (.msi)",
    "============================================================",
    "",
    "Este pacote pode ser compartilhado diretamente com outros usuarios.",
    "",
    "1) InsightUtil-Agente.msi (Conectar computadores para monitoramento)",
    "   - Execute com duplo clique no computador que deseja monitorar.",
    "   - Ao concluir, o configurador do Agente abrira automaticamente.",
    "   - Informe a URL da instancia: " + $urlGuia,
    "   - Cole a Chave de Vinculo (Enrollment Key) obtida no painel web",
    "     em Configuracoes -> Instaladores MSI (ou sua conta criada na nuvem).",
    "   - Clique em 'Salvar e Conectar'. O host aparecera em tempo real.",
    "",
    "2) InsightUtil-Setup.msi (Instalar uma instancia local completa)",
    "   - Execute com duplo clique na maquina que hospedara a instancia.",
    "   - No primeiro uso, preencha PostgreSQL + nome/e-mail/senha do Admin.",
    "   - O assistente aplica as migrations e abre o painel automaticamente.",
    "",
    "3) Integridade dos arquivos (SHA-256)",
    "   - Consulte o arquivo SHA256SUMS.txt nesta pasta para validar os hashes",
    "     com o comando: Get-FileHash .\InsightUtil-Agente.msi -Algorithm SHA256",
    ""
)
$readmeFile = Join-Path $OutputDir "LEIA-ME-INSTALACAO.txt"
[System.IO.File]::WriteAllLines($readmeFile, $readmeLines, (New-Object System.Text.UTF8Encoding($false)))

Write-Host ""
Write-Host "==============================================" -ForegroundColor Green
Write-Host (U "  Instaladores MSI prontos para uso e compartilhamento!") -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Green
Write-Host ""
Write-Host ((U "  Pasta no reposit\u00f3rio: ") + $repoOutputDir) -ForegroundColor Gray
Write-Host ((U "  Pasta na m\u00e1quina (compartilh\u00e1vel): ") + $OutputDir) -ForegroundColor Cyan
Write-Host ""
Get-ChildItem -Path $OutputDir -Filter "*.msi" | ForEach-Object {
    $mb = [Math]::Round($_.Length / 1MB, 2)
    $sha = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    Write-Host ("  - " + $_.FullName + " (" + $mb + " MB)") -ForegroundColor White
    Write-Host ("    SHA-256: " + $sha) -ForegroundColor DarkGray
}
Write-Host ("  - " + $shaFile) -ForegroundColor Gray
Write-Host ("  - " + $readmeFile) -ForegroundColor Gray
Write-Host ""

if ($OpenFolder) {
    Start-Process explorer.exe -ArgumentList ('"' + $OutputDir + '"')
}

if ($InstallSetup) {
    $setupMsi = Join-Path $OutputDir "InsightUtil-Setup.msi"
    if (Test-Path $setupMsi) {
        Write-Host (U "Iniciando instala\u00e7\u00e3o local de InsightUtil-Setup.msi...") -ForegroundColor Yellow
        Start-Process msiexec.exe -ArgumentList ('/i "' + $setupMsi + '"')
    }
}

if ($InstallAgent) {
    $agentMsi = Join-Path $OutputDir "InsightUtil-Agente.msi"
    if (Test-Path $agentMsi) {
        Write-Host (U "Iniciando instala\u00e7\u00e3o local de InsightUtil-Agente.msi...") -ForegroundColor Yellow
        Start-Process msiexec.exe -ArgumentList ('/i "' + $agentMsi + '"')
    }
}
