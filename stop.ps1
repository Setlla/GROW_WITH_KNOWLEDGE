$ErrorActionPreference = 'Stop'
$platformPidFile = Join-Path $PSScriptRoot 'data/server.pid'
if (-not (Test-Path -LiteralPath $platformPidFile)) { Write-Output 'No recorded background server.'; exit 0 }
$platformProcessId = [int](Get-Content -LiteralPath $platformPidFile)
$platformProcessInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $platformProcessId"
$platformServerPath = Join-Path $PSScriptRoot 'server.py'
if ($platformProcessInfo -and $platformProcessInfo.CommandLine.Contains($platformServerPath)) {
    Stop-Process -Id $platformProcessId
    Remove-Item -LiteralPath $platformPidFile
    Write-Output 'Zhiya stopped.'
} elseif ($platformProcessInfo) {
    throw 'Recorded PID belongs to another command; it was not stopped.'
} else {
    Remove-Item -LiteralPath $platformPidFile
    Write-Output 'The recorded server has already exited.'
}
