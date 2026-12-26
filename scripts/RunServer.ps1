param(
    [string]$BindHost = "",
    [int]$Port = 0,
    [switch]$Background
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$fe = Join-Path (Split-Path -Parent $root) "ProjectFeather\dist\release\feather.exe"
$argList = @("run", "server\Main.fe")
if ($BindHost -ne "") {
    $argList += "--"
    $argList += $BindHost
    if ($Port -gt 0) { $argList += "$Port" }
}

if ($Background) {
    $logOut = Join-Path $root "server.log"
    $logErr = Join-Path $root "server.err.log"
    $proc = Start-Process -FilePath $fe -ArgumentList $argList -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $logOut -RedirectStandardError $logErr -PassThru
    Set-Content -Path (Join-Path $root "server.pid") -Value "$($proc.Id)"
    Write-Output "ArtificialCard backend server started in background (PID: $($proc.Id)). Logs: $logOut"
} else {
    Push-Location $root
    try {
        & $fe @argList
    } finally {
        Pop-Location
    }
}
