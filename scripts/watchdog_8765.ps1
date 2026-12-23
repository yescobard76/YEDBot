[CmdletBinding()]
param(
    [string]$HealthUrl = "http://127.0.0.1:8765/api/health",
    [int]$Port = 8765,
    [string]$RepoRoot = "",
    [string]$PythonPath = "",
    [string]$ServerScript = "run.py",
    [int]$IntervalSeconds = 15,
    [int]$FailureThreshold = 3,
    [int]$StartTimeoutSeconds = 90,
    [int]$MaxRestartsPerHour = 5,
    [string]$LogPath = "",
    [string]$StopFile = "",
    [string]$MutexName = "",
    [switch]$Once,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

if (-not $PSBoundParameters.ContainsKey("Port")) {
    try {
        $uri = [System.Uri]$HealthUrl
        if ($uri.Port -gt 0) { $Port = $uri.Port }
    } catch { }
}

if ([string]::IsNullOrWhiteSpace($MutexName)) {
    $MutexName = "Local\YEDBot-$Port-Watchdog"
}

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = Split-Path -Parent $PSScriptRoot
}
$RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
if ([string]::IsNullOrWhiteSpace($LogPath)) {
    $LogPath = Join-Path $RepoRoot "logs\watchdog_8765.log"
}
if ([string]::IsNullOrWhiteSpace($StopFile)) {
    $StopFile = Join-Path $RepoRoot "logs\watchdog_8765.stop"
}
$LogPath = [System.IO.Path]::GetFullPath($LogPath)
$StopFile = [System.IO.Path]::GetFullPath($StopFile)
if ([string]::IsNullOrWhiteSpace($PythonPath)) {
    $venvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $venvPython) {
        $PythonPath = $venvPython
    } else {
        $PythonPath = "python.exe"
    }
}

function Write-WatchdogLog {
    param([string]$Level, [string]$Message)
    $line = "{0} [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Message
    try {
        $dir = Split-Path -Parent $LogPath
        if ($dir -and -not (Test-Path -LiteralPath $dir)) {
            New-Item -ItemType Directory -Path $dir -Force | Out-Null
        }
        if ((Test-Path -LiteralPath $LogPath) -and ((Get-Item -LiteralPath $LogPath).Length -gt 5MB)) {
            Move-Item -LiteralPath $LogPath -Destination "$LogPath.1" -Force
        }
        Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
    } catch { }
}

function Test-Health {
    try {
        $resp = Invoke-WebRequest -Uri $HealthUrl -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ([int]$resp.StatusCode -ne 200) { return $false }
        $payload = $resp.Content | ConvertFrom-Json
        return ($payload.status -eq "ok")
    } catch {
        return $false
    }
}

function Get-ListenerPid {
    try {
        $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
        if ($conn) { return [int]$conn.OwningProcess }
    } catch { }
    try {
        foreach ($line in (netstat -ano -p TCP)) {
            if ($line -match "LISTENING" -and $line -match "[:.]$Port\s+\S+\s+LISTENING\s+(\d+)") {
                return [int]$Matches[1]
            }
        }
    } catch { }
    return $null
}

function Stop-Server {
    $listenerPid = Get-ListenerPid
    if ($null -eq $listenerPid) { return $true }
    $proc = Get-Process -Id $listenerPid -ErrorAction SilentlyContinue
    if ($null -eq $proc) { return $true }
    if ($proc.ProcessName -notmatch "^python") {
        Write-WatchdogLog "ERROR" "Port $Port is used by $($proc.ProcessName) (PID $listenerPid); not killing it"
        return $false
    }
    Write-WatchdogLog "WARN" "Stopping server PID $listenerPid"
    try {
        Stop-Process -Id $listenerPid -Force -ErrorAction Stop
    } catch {
        Write-WatchdogLog "ERROR" "Could not stop PID ${listenerPid}: $($_.Exception.Message)"
        return $false
    }
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 500
        if ($null -eq (Get-ListenerPid)) { return $true }
    }
    Write-WatchdogLog "ERROR" "Port $Port is still in use after stopping PID $listenerPid"
    return $false
}

function Start-Server {
    $logsDir = Join-Path $RepoRoot "logs"
    if (-not (Test-Path -LiteralPath $logsDir)) {
        New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
    }
    $outLog = Join-Path $logsDir "server_8765.log"
    $errLog = Join-Path $logsDir "server_8765.err.log"
    foreach ($file in @($outLog, $errLog)) {
        if (Test-Path -LiteralPath $file) {
            Move-Item -LiteralPath $file -Destination "$file.1" -Force
        }
    }
    $env:YED_OPEN = "0"
    $env:YED_PORT = [string]$Port
    try {
        $proc = Start-Process -FilePath $PythonPath -ArgumentList @($ServerScript) -WorkingDirectory $RepoRoot -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru -ErrorAction Stop
        Write-WatchdogLog "INFO" "Started server PID $($proc.Id)"
        return $true
    } catch {
        Write-WatchdogLog "ERROR" "Could not start server: $($_.Exception.Message)"
        return $false
    }
}

function Wait-Health {
    param([int]$TimeoutSeconds)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-Path -LiteralPath $StopFile) { return $false }
        Start-Sleep -Seconds 2
        if (Test-Health) { return $true }
    }
    return $false
}

$script:RestartTimes = @()

function Restart-Server {
    param([string]$Reason)
    if (Test-Path -LiteralPath $StopFile) {
        Write-WatchdogLog "INFO" "Stop file present; not restarting"
        return $false
    }
    if ($DryRun) {
        Write-WatchdogLog "WARN" "DRY-RUN: would restart server ($Reason)"
        return $true
    }
    $now = Get-Date
    $script:RestartTimes = @($script:RestartTimes | Where-Object { ($now - $_).TotalHours -lt 1 })
    if ($script:RestartTimes.Count -ge $MaxRestartsPerHour) {
        Write-WatchdogLog "ERROR" "Restart limit reached ($MaxRestartsPerHour per hour)"
        return $false
    }
    $script:RestartTimes += $now
    Write-WatchdogLog "WARN" "Restarting server: $Reason"
    if (-not (Stop-Server)) { return $false }
    if (-not (Start-Server)) { return $false }
    if (Wait-Health -TimeoutSeconds $StartTimeoutSeconds) {
        Write-WatchdogLog "INFO" "Health OK after restart"
        return $true
    }
    Write-WatchdogLog "ERROR" "Health still failing after $StartTimeoutSeconds s"
    return $false
}

$mutex = New-Object -TypeName System.Threading.Mutex -ArgumentList $false, $MutexName
$hasMutex = $false
try {
    try { $hasMutex = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $hasMutex = $true }
} catch { }
if (-not $hasMutex) {
    Write-WatchdogLog "INFO" "Another watchdog instance is already running"
    $mutex.Dispose()
    exit 0
}

$exitCode = 0
try {
    if (Test-Path -LiteralPath $StopFile) {
        Write-WatchdogLog "INFO" "Stop file present; watchdog exits"
        $exitCode = 0
    } elseif ($Once) {
        if (Test-Health) {
            Write-WatchdogLog "INFO" "Health OK"
            $exitCode = 0
        } else {
            Write-WatchdogLog "WARN" "Health check failed"
            if (Restart-Server -Reason "health check failed") { $exitCode = 0 } else { $exitCode = 1 }
        }
    } else {
        Write-WatchdogLog "INFO" "Watchdog started (PID $PID, health $HealthUrl, port $Port, interval ${IntervalSeconds}s)"
        $consecutiveFailures = 0
        $wasHealthy = $true
        $lastHeartbeat = Get-Date
        while ($true) {
            if (Test-Path -LiteralPath $StopFile) {
                Write-WatchdogLog "INFO" "Stop file detected; watchdog exits"
                break
            }
            if (Test-Health) {
                if (-not $wasHealthy) {
                    Write-WatchdogLog "INFO" "Health recovered"
                }
                $wasHealthy = $true
                $consecutiveFailures = 0
                if (((Get-Date) - $lastHeartbeat).TotalMinutes -ge 15) {
                    Write-WatchdogLog "INFO" "Heartbeat: health OK"
                    $lastHeartbeat = Get-Date
                }
            } else {
                $wasHealthy = $false
                $consecutiveFailures++
                Write-WatchdogLog "WARN" "Health failed ($consecutiveFailures/$FailureThreshold)"
                if ($consecutiveFailures -ge $FailureThreshold) {
                    if (Restart-Server -Reason "$consecutiveFailures consecutive failures") {
                        $consecutiveFailures = 0
                        $wasHealthy = $true
                        $lastHeartbeat = Get-Date
                    } else {
                        Start-Sleep -Seconds 30
                    }
                }
            }
            Start-Sleep -Seconds $IntervalSeconds
        }
    }
} catch {
    Write-WatchdogLog "ERROR" "Unhandled error: $($_.Exception.Message)"
    $exitCode = 1
} finally {
    if ($hasMutex) {
        try { $mutex.ReleaseMutex() } catch { }
    }
    $mutex.Dispose()
}
exit $exitCode
