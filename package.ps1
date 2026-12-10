param(
    [switch]$SkipBuild
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not $SkipBuild) {
    & "$PSScriptRoot\build.ps1"
}

$source = Join-Path $PSScriptRoot "dist\WeToolPro-Replica"
if (-not (Test-Path $source)) { throw "dist not found; run build.ps1 first" }

$release = Join-Path $PSScriptRoot "release"
New-Item -ItemType Directory -Force -Path $release | Out-Null

# Runtime data is seeded on first launch; never ship a user's local database.
$stage = Join-Path $release "stage\WeToolPro-Replica"
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force -Path (Split-Path $stage) | Out-Null
robocopy $source $stage /E /XD (Join-Path $source "data") /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed with exit code $LASTEXITCODE" }
$delivery = Join-Path $PSScriptRoot "DELIVERY.md"
if (Test-Path $delivery) { Copy-Item $delivery (Join-Path $stage "DELIVERY.md") -Force }
$deliveryZh = Join-Path $PSScriptRoot "交付说明.md"
if (Test-Path $deliveryZh) { Copy-Item $deliveryZh (Join-Path $stage "交付说明.md") -Force }
foreach ($name in @("updater.ps1", "VERSION")) {
    $src = Join-Path $PSScriptRoot $name
    if (Test-Path $src) { Copy-Item $src (Join-Path $stage $name) -Force }
}
Get-ChildItem -Path $PSScriptRoot -Filter "*.cmd" -File | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $stage $_.Name) -Force
}

$zip = Join-Path $release "WeToolPro-Replica-win64.zip"
Remove-Item -Force $zip -ErrorAction SilentlyContinue
Compress-Archive -Path $stage -DestinationPath $zip -CompressionLevel Optimal

# Source package: excludes build output, runtime data and analysis scratch.
$srcStage = Join-Path $release "stage\WeToolReplica"
if (Test-Path $srcStage) { Remove-Item -Recurse -Force $srcStage }
robocopy $PSScriptRoot $srcStage /E /XD build dist data _analysis __pycache__ .venv release /XF *.pyc | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed with exit code $LASTEXITCODE" }
$srcZip = Join-Path $release "WeToolPro-Replica-src.zip"
Remove-Item -Force $srcZip -ErrorAction SilentlyContinue
Compress-Archive -Path $srcStage -DestinationPath $srcZip -CompressionLevel Optimal

Remove-Item -Recurse -Force (Join-Path $release "stage")
Write-Host "Packaged: $zip"
Write-Host "Source:  $srcZip"
exit 0
