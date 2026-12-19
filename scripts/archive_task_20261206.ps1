$ErrorActionPreference = 'Stop'

$root = 'C:\Users\<user>\Freebuff\projects\YEDBot'
$name = 'YEDBot-Forward-Autorun'

# One-shot: solo tiene sentido desde el estado previo al archivo. Si la tarea ya
# no existe, no hay nada que exportar ni desregistrar y el script termina sin error.
$task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if (-not $task) {
    Write-Output "$name ya no esta registrada; nada que exportar ni desregistrar."
    exit 0
}

$taskDir = Join-Path $root 'archive\forwards_20261206\task'
New-Item -ItemType Directory -Force -Path $taskDir | Out-Null

$info = Get-ScheduledTaskInfo -TaskName $name

# XML completo de la tarea, para poder recrearla exactamente.
$xml = Export-ScheduledTask -TaskName $name
$xmlPath = Join-Path $taskDir "$name.xml"
Set-Content -Path $xmlPath -Value $xml -Encoding Unicode  # la declaracion del XML es UTF-16

# Snapshot legible del estado y de la accion.
$snapshot = [pscustomobject]@{
    exported_at_utc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    task_name       = $name
    state           = $task.State.ToString()
    last_run_time   = $info.LastRunTime.ToString('yyyy-MM-ddTHH:mm:ss')
    last_result     = $info.LastTaskResult
    next_run_time   = $info.NextRunTime.ToString('yyyy-MM-ddTHH:mm:ss')
    missed_runs     = $info.NumberOfMissedRuns
    actions         = @($task.Actions | ForEach-Object {
        [pscustomobject]@{
            execute          = $_.Execute
            arguments        = $_.Arguments
            working_directory = $_.WorkingDirectory
        }
    })
}
$snapshotPath = Join-Path $taskDir 'task_info.json'
# JSON UTF-8 sin BOM, para que cualquier parser estricto lo acepte.
$snapshotJson = $snapshot | ConvertTo-Json -Depth 5
[IO.File]::WriteAllText($snapshotPath, $snapshotJson, (New-Object System.Text.UTF8Encoding($false)))

# Desregistrar SOLO esta tarea.
Unregister-ScheduledTask -TaskName $name -Confirm:$false

# Verificacion posterior.
$stillThere = $null -ne (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue)
$otherTasks = Get-ScheduledTask | Where-Object { $_.TaskName -like 'YEDBot*' } |
    Select-Object TaskName, State

[pscustomobject]@{
    task_removed      = (-not $stillThere)
    remaining_yedbot  = @($otherTasks)
} | ConvertTo-Json -Depth 5
