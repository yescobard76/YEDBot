[CmdletBinding()]
param(
    [int]$Port = 8781,
    [string]$Address = "127.0.0.1",
    [int]$IntervalSeconds = 30,
    [int]$FailureThreshold = 2,
    [int]$MaxBarAgeMinutes = 8,
    [switch]$RequireData,
    [string]$LogPath = "",
    [string]$AlertFile = "",
    [switch]$Once,
    [switch]$Restart,
    [switch]$NoPopup
)

$ErrorActionPreference = "Stop"
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$logs = Join-Path $project "logs"
if ([string]::IsNullOrWhiteSpace($LogPath)) { $LogPath = Join-Path $logs "watchdog_live_feed.log" }
if ([string]::IsNullOrWhiteSpace($AlertFile)) { $AlertFile = Join-Path $logs "WATCHDOG_LIVE_FEED_ALERT.txt" }
New-Item -ItemType Directory -Force -Path $logs | Out-Null

function Write-Log([string]$Level, [string]$Message) {
    $line = "{0} [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Message
    Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
    Write-Host $line
}

function Get-PidFromFile([string]$File) {
    if (-not (Test-Path -LiteralPath $File)) { return $null }
    $raw = (Get-Content -LiteralPath $File -ErrorAction SilentlyContinue | Select-Object -First 1)
    $value = 0
    if ([int]::TryParse($raw, [ref]$value) -and $value -gt 0) { return $value }
    return $null
}

function Get-ListenerPid {
    try {
        $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop |
            Where-Object { $_.LocalAddress -eq $Address } | Select-Object -First 1
        if ($conn) { return [int]$conn.OwningProcess }
    } catch { }
    return $null
}

function Test-Health {
    $bridge = Get-PidFromFile (Join-Path $logs "live_feed_bridge.pid")
    $shadow = Get-PidFromFile (Join-Path $logs "live_feed_shadow.pid")
    if ($null -eq $bridge -or $null -eq (Get-Process -Id $bridge -ErrorAction SilentlyContinue)) {
        return @{ Healthy = $false; Reason = "el puente no esta vivo" }
    }
    $listener = Get-ListenerPid
    if ($listener -ne $bridge) {
        return @{ Healthy = $false; Reason = "el listener $Port no pertenece al PID $bridge" }
    }
    if ($null -eq $shadow -or $null -eq (Get-Process -Id $shadow -ErrorAction SilentlyContinue)) {
        return @{ Healthy = $false; Reason = "la sombra no esta viva" }
    }
    try {
        $state = Invoke-RestMethod -Uri "http://${Address}:$Port/state" -TimeoutSec 3
        if (-not $state.ok) { return @{ Healthy = $false; Reason = "state sin ok" } }
    } catch {
        return @{ Healthy = $false; Reason = "no responde /state" }
    }

    # Sin barras recientes el puente parece vivo pero el forward esta ciego.
    $east = [System.TimeZoneInfo]::FindSystemTimeZoneById("Eastern Standard Time")
    $etNow = [System.TimeZoneInfo]::ConvertTimeFromUtc([DateTime]::UtcNow, $east)
    $inSession = $etNow.DayOfWeek -notin @([DayOfWeek]::Saturday, [DayOfWeek]::Sunday) -and
        ($etNow.TimeOfDay.TotalMinutes -ge 570) -and ($etNow.TimeOfDay.TotalMinutes -lt 960)
    $newest = $null
    foreach ($item in $state.last.PSObject.Properties) {
        $ts = $item.Value.ts
        if ($null -ne $ts -and ($null -eq $newest -or $ts -gt $newest)) { $newest = $ts }
    }
    if ($null -eq $newest) {
        if ($RequireData -and $inSession) {
            return @{ Healthy = $false; Reason = "sin ninguna barra en sesion" }
        }
        return @{ Healthy = $true; Reason = "puente y sombra vivos; sin barras todavia" }
    }
    if ($inSession) {
        $barTime = [DateTimeOffset]::FromUnixTimeSeconds([long]$newest).UtcDateTime
        $age = ([DateTime]::UtcNow - $barTime).TotalMinutes
        if ($age -gt $MaxBarAgeMinutes) {
            return @{ Healthy = $false; Reason = ("sin barras hace {0:N0} min (max {1})" -f $age, $MaxBarAgeMinutes) }
        }
    }
    return @{ Healthy = $true; Reason = "puente, sombra y barras al dia" }
}

function Set-Alert([string]$Reason) {
    $text = @(
        "ALERTA - fuente de barras en vivo sin servicio",
        "Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')",
        "Motivo: $Reason",
        "Revisar: $LogPath",
        "Arrancar: powershell -NoProfile -ExecutionPolicy Bypass -File $(Join-Path $project 'var\live_feed\start_live_feed.ps1')"
    ) -join [Environment]::NewLine
    $tmp = "$AlertFile.tmp"
    Set-Content -LiteralPath $tmp -Value $text -Encoding UTF8
    Move-Item -LiteralPath $tmp -Destination $AlertFile -Force
}

function Clear-Alert {
    if (Test-Path -LiteralPath $AlertFile) { Remove-Item -LiteralPath $AlertFile -Force }
}

function Invoke-Check {
    $result = Test-Health
    if ($result.Healthy) {
        Write-Log "INFO" "sano: $($result.Reason)"
        Clear-Alert
        return 0
    }
    Write-Log "ERROR" "caido: $($result.Reason)"
    Set-Alert $result.Reason
    if ($Restart) {
        Write-Log "INFO" "reiniciando puente y sombra"
        try {
            & (Join-Path $project "var\live_feed\start_live_feed.ps1") -Port $Port -Address $Address | Out-Null
        } catch {
            Write-Log "ERROR" "el reinicio fallo: $($_.Exception.Message)"
        }
    }
    if (-not $NoPopup) {
        try {
            Add-Type -AssemblyName System.Windows.Forms
            [System.Windows.Forms.MessageBox]::Show($result.Reason, "Live feed sin servicio") | Out-Null
        } catch { }
    }
    return 2
}

if ($Once) {
    exit (Invoke-Check)
}

$mutex = New-Object System.Threading.Mutex($false, "Local\YEDBot-LiveFeed-Watchdog")
if (-not $mutex.WaitOne(0)) { exit 0 }
$failures = 0
Write-Log "INFO" "vigilante iniciado (puerto $Port, cada $IntervalSeconds s)"
try {
    while ($true) {
        $result = Test-Health
        if ($result.Healthy) {
            if ($failures -gt 0) { Write-Log "INFO" "recuperado: $($result.Reason)" }
            $failures = 0
            Clear-Alert
        } else {
            $failures++
            Write-Log "WARN" "fallo $failures/$FailureThreshold`: $($result.Reason)"
            if ($failures -ge $FailureThreshold) {
                Set-Alert $result.Reason
                Write-Log "ERROR" "alerta: $($result.Reason)"
                if ($Restart) {
                    & (Join-Path $project "var\live_feed\start_live_feed.ps1") -Port $Port -Address $Address | Out-Null
                }
            }
        }
        Start-Sleep -Seconds $IntervalSeconds
    }
} finally {
    $mutex.ReleaseMutex()
}
