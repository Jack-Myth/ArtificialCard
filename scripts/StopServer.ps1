$root = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $root "server.pid"
if (Test-Path $pidFile) {
    $srvPid = (Get-Content $pidFile -Raw).Trim()
    try {
        Stop-Process -Id ([int]$srvPid) -Force -ErrorAction Stop
        Write-Output "Stopped ArtificialCard backend server (PID: $srvPid)."
    } catch {
        Write-Output "Server PID $srvPid is not running."
    }
    Remove-Item -Force $pidFile -ErrorAction SilentlyContinue
} else {
    Write-Output "No server.pid found."
}
