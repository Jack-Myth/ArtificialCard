param(
    [string]$Mode = "menu"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$fe = Join-Path (Split-Path -Parent $root) "ProjectFeather\dist\release\feather.exe"
$env:RENDERKIT_ROOT = Join-Path $root "vendor\RenderKit"
$env:RENDERKIT_ASSETS = Join-Path $root "assets"
Push-Location $root
try {
    & $fe run "client\Main.fe" -- $Mode
} finally {
    Pop-Location
}
