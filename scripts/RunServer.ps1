param(
    [string]$BindHost = "127.0.0.1"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$fe = Join-Path (Split-Path -Parent $root) "ProjectFeather\dist\release\feather.exe"
Push-Location $root
try {
    & $fe run "server\Main.fe" -- $BindHost
} finally {
    Pop-Location
}
