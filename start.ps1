$ErrorActionPreference = 'Stop'
$platformRoot = $PSScriptRoot
$platformPort = 8765
$platformUrl = "http://127.0.0.1:$platformPort"
$platformExpectedVersion = (Get-Content -LiteralPath (Join-Path $platformRoot 'VERSION') -Raw).Trim()
try {
    $platformHealth = Invoke-RestMethod -Uri "$platformUrl/api/health" -TimeoutSec 2
    if ($platformHealth.app -eq 'zhiya' -and $platformHealth.version -eq $platformExpectedVersion) {
        Write-Output "Zhiya is already running: $platformUrl"
        exit 0
    }
    if ($platformHealth.app -eq 'zhiya') {
        Write-Output 'Updating the background server to the current version.'
        powershell -ExecutionPolicy Bypass -File (Join-Path $platformRoot 'stop.ps1')
        if ($LASTEXITCODE -ne 0) { throw 'Previous platform server could not be stopped.' }
    }
} catch { }
$platformPython = (Get-Command python -ErrorAction Stop).Source
New-Item -ItemType Directory -Path (Join-Path $platformRoot 'data') -Force | Out-Null
$platformArgs = @('"' + (Join-Path $platformRoot 'server.py') + '"', '--host', '0.0.0.0', '--port', "$platformPort")
$platformProcess = Start-Process -FilePath $platformPython -ArgumentList $platformArgs -WorkingDirectory $platformRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $platformRoot 'data/server.log') -RedirectStandardError (Join-Path $platformRoot 'data/server-error.log') -PassThru
$platformProcess.Id | Set-Content -LiteralPath (Join-Path $platformRoot 'data/server.pid')
Write-Output "Zhiya starting in background (PID $($platformProcess.Id)): $platformUrl"
Write-Output 'For a tablet on the same network, replace 127.0.0.1 with this PC Wi-Fi IPv4 address.'
