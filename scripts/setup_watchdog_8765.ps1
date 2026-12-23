$watchdog = Join-Path $PSScriptRoot "watchdog_8765.ps1"
if (-not (Test-Path -LiteralPath $watchdog)) {
    throw "Missing $watchdog"
}

$action = New-ScheduledTaskAction `
    -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" `
    -Argument ('-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $watchdog + '"')

$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -StartWhenAvailable

Register-ScheduledTask `
    -TaskName "YEDBot-8765-Watchdog" `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "YEDBot watchdog: checks /api/health and restarts the server if it is down." `
    -Force | Out-Null

Get-ScheduledTask -TaskName "YEDBot-8765-Watchdog" | Select-Object TaskName, State
