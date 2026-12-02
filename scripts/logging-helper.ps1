# Helper compartilhado de logs estruturados - InsightUtil
# Formato padronizado: YYYY-MM-DD HH:mm:ss.fff | SERVICO | MENSAGEM
# Grava em:
#   - logs\YYYY-MM-DD\<servico>.log
#   - logs\YYYY-MM-DD\insightutil-all.log (unificado e ordenado cronologicamente)

$script:AnsiRegex = [regex]'\x1B\[[0-9;?]*[ -/]*[@-~]'
$script:Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Initialize-InsightUtilLogging {
    param(
        [Parameter(Mandatory = $true)][string]$ProjectRoot,
        [Parameter(Mandatory = $true)][string]$ServiceName
    )

    $dateFolder = (Get-Date).ToString("yyyy-MM-dd")
    $logDir = Join-Path (Join-Path $ProjectRoot "logs") $dateFolder
    if (-not (Test-Path $logDir)) {
        New-Item -ItemType Directory -Path $logDir -Force | Out-Null
    }

    $safeFile = ($ServiceName.ToLower() -replace '[^a-z0-9_-]', '')
    return [PSCustomObject]@{
        DateDir        = $logDir
        ServiceName    = $ServiceName.ToUpper()
        ServiceLogPath = Join-Path $logDir "$safeFile.log"
        UnifiedLogPath = Join-Path $logDir "insightutil-all.log"
    }
}

function Write-ServiceLogLine {
    param(
        [Parameter(Mandatory = $true)][PSCustomObject]$LogCtx,
        [AllowEmptyString()][string]$Message,
        [string]$Color = ""
    )

    if ($null -eq $Message) { return }
    $clean = $script:AnsiRegex.Replace($Message, "").TrimEnd("`r", "`n")
    if ([string]::IsNullOrWhiteSpace($clean)) { return }

    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss.fff")
    $svc = $LogCtx.ServiceName.PadRight(12)
    $formatted = "$ts | $svc | $clean"

    $mutex = $null
    $acquired = $false
    try {
        $mutex = New-Object System.Threading.Mutex($false, "Local\InsightUtilLogFileMutex")
        try {
            $acquired = $mutex.WaitOne(2000)
        } catch [System.Threading.AbandonedMutexException] {
            $acquired = $true
        }
        [System.IO.File]::AppendAllText($LogCtx.ServiceLogPath, $formatted + [Environment]::NewLine, $script:Utf8NoBom)
        [System.IO.File]::AppendAllText($LogCtx.UnifiedLogPath, $formatted + [Environment]::NewLine, $script:Utf8NoBom)
    } catch {
        # Fallback silencioso para nunca derrubar o servico por lock temporario
    } finally {
        if ($acquired -and $null -ne $mutex) {
            try { $mutex.ReleaseMutex() } catch {}
        }
        if ($null -ne $mutex) {
            try { $mutex.Dispose() } catch {}
        }
    }

    if ([string]::IsNullOrEmpty($Color)) {
        if ($clean -match '(?i)\b(ERROR|ERRO|CRITICAL|EXCEPTION|TRACEBACK|FALHA)\b') {
            Write-Host $formatted -ForegroundColor Red
        } elseif ($clean -match '(?i)\b(WARNING|WARN|AVISO)\b') {
            Write-Host $formatted -ForegroundColor Yellow
        } else {
            Write-Host $formatted
        }
    } else {
        Write-Host $formatted -ForegroundColor $Color
    }
}

function Invoke-LoggedNativeCommand {
    param(
        [Parameter(Mandatory = $true)][PSCustomObject]$LogCtx,
        [Parameter(Mandatory = $true)][scriptblock]$Command
    )

    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Command 2>&1 | ForEach-Object {
            if ($_ -is [System.Management.Automation.ErrorRecord]) {
                $line = $_.ToString()
            } else {
                $line = [string]$_
            }
            Write-ServiceLogLine -LogCtx $LogCtx -Message $line
        }
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevPref
    }
}
