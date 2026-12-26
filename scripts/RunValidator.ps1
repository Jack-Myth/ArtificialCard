param(
    [int]$Matches = 50
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$fe = Join-Path (Split-Path -Parent $root) "ProjectFeather\dist\release\feather.exe"
Push-Location $root
try {
    & $fe run "tools\BalanceValidator.fe" -- $Matches
} finally {
    Pop-Location
}
