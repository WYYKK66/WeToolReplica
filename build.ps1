param(
    [switch]$Clean
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($Clean) {
    Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
}

if (Test-Path "bridge/build_bridge.ps1") {
    & powershell -ExecutionPolicy Bypass -File "bridge/build_bridge.ps1"
    if ($LASTEXITCODE -ne 0) { throw "bridge build failed" }
}

if (-not (Test-Path "assets/app.ico")) {
    python -c "from PIL import Image; Image.open('assets/logo.png').convert('RGBA').save('assets/app.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
}

python -m PyInstaller --noconfirm WeToolReplica.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
Write-Host ""
Write-Host "Built: $PSScriptRoot\dist\WeToolPro-Replica\WeToolPro-Replica.exe"
exit 0
