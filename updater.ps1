# WeToolPro-Replica GitHub updater
# 只需修改下面两行，换成你的 GitHub 用户名和仓库名。
$Owner = "WYYKK66"
$Repo  = "WeToolReplica"
$AssetName = "WeToolPro-Replica-win64.zip"

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$InstallRoot = $PSScriptRoot
$LocalVersionFile = Join-Path $InstallRoot "VERSION"
$ExePath = Join-Path $InstallRoot "WeToolPro-Replica.exe"

if ($Owner -eq "YOUR_GITHUB_USER") {
    throw "请先打开 updater.ps1，把 `$Owner / `$Repo 改成你的 GitHub 用户名和仓库名。"
}
if (-not (Test-Path $ExePath)) {
    throw "此 updater.ps1 必须放在 WeToolPro-Replica 运行包目录内，且旁边要有 WeToolPro-Replica.exe。"
}

function Get-LocalVersion {
    if (Test-Path $LocalVersionFile) {
        $v = (Get-Content $LocalVersionFile -Raw).Trim()
        if ($v) { return $v }
    }
    return "0.0.0"
}

function Compare-Version([string]$A, [string]$B) {
    try { return ([version]$A).CompareTo([version]$B) }
    catch { return [string]::Compare($A, $B, $true) }
}

$local = Get-LocalVersion
Write-Host "当前版本: $local"
Write-Host "正在检查 GitHub Releases..."

$headers = @{
    "User-Agent" = "WeToolPro-Replica-Updater"
    "Accept"     = "application/vnd.github+json"
}
$api = "https://api.github.com/repos/$Owner/$Repo/releases/latest"
$release = Invoke-RestMethod -Uri $api -Headers $headers -Method Get

$latest = ([string]$release.tag_name).TrimStart("v") -replace "-.*$", ""
if (-not $latest) { throw "GitHub Release 没有可识别的 tag_name。" }
Write-Host "最新版本: $latest"

if ((Compare-Version $latest $local) -le 0) {
    Write-Host "已经是最新版本，无需更新。"
    exit 0
}

$asset = @($release.assets) | Where-Object { $_.name -eq $AssetName } | Select-Object -First 1
if (-not $asset) {
    throw "最新 Release 中没有找到资源 $AssetName。请确认 GitHub Actions 已上传运行包。"
}

$running = @(Get-Process -Name "WeToolPro-Replica" -ErrorAction SilentlyContinue)
if ($running.Count -gt 0) {
    throw "请先关闭 WeToolPro-Replica，再重新运行更新。"
}

$tmp = Join-Path ([IO.Path]::GetTempPath()) ("WeToolUpdate_" + [guid]::NewGuid().ToString("N"))
$zip = Join-Path $tmp $AssetName
$extract = Join-Path $tmp "extract"
New-Item -ItemType Directory -Force -Path $extract | Out-Null
try {
    Write-Host "正在下载: $($asset.browser_download_url)"
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip -Headers @{ "User-Agent" = "WeToolPro-Replica-Updater" } -UseBasicParsing
    Expand-Archive -Path $zip -DestinationPath $extract -Force

    $payload = Get-ChildItem -Path $extract -Directory |
        Where-Object { Test-Path (Join-Path $_.FullName "WeToolPro-Replica.exe") } |
        Select-Object -First 1
    if (-not $payload) {
        $found = Get-ChildItem -Path $extract -Filter "WeToolPro-Replica.exe" -Recurse -File |
            Select-Object -First 1
        if ($found) { $payload = $found.Directory }
    }
    if (-not $payload) { throw "下载包中找不到 WeToolPro-Replica.exe。" }

    Write-Host "正在替换程序文件（保留 data 数据目录）..."
    $robocopyArgs = @(
        $payload.FullName, $InstallRoot, "/E", "/XD", (Join-Path $payload.FullName "data"),
        "/NFL", "/NDL", "/NJH", "/NJS", "/NP"
    )
    & robocopy @robocopyArgs | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "文件替换失败，robocopy exit code $LASTEXITCODE" }

    Set-Content -Path $LocalVersionFile -Value $latest -Encoding ASCII
    Write-Host "更新完成: $local -> $latest"
    Start-Process -FilePath $ExePath -WorkingDirectory $InstallRoot
}
finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
