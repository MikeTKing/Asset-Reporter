# scripts/schedule_task.ps1
# Registers a Windows Scheduled Task to run the collector every 6 hours.
# Run as Administrator.

$TaskName    = "ITAssetReporter"
$ScriptPath  = "$PSScriptRoot\..\main.py"
$PythonExe   = (Get-Command python).Source

$Action  = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "main.py collect" `
    -WorkingDirectory (Split-Path $ScriptPath)

$Trigger = New-ScheduledTaskTrigger -RepetitionInterval (New-TimeSpan -Hours 6) -Once -At (Get-Date)

$Settings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 5) `
    -RestartCount 2 `
    -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -RunLevel Highest `
    -Force

Write-Host "[+] Scheduled task '$TaskName' registered. Runs every 6 hours."
