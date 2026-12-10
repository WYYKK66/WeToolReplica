# Build the x86 QWeBasic bridge with the .NET Framework compiler shipped in Windows.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$csc = Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) {
    throw "csc.exe not found: $csc"
}
$out = Join-Path $root "WeToolBridge.exe"
& $csc /nologo /target:exe /platform:x86 /optimize+ /out:$out `
    /r:System.dll /r:System.Core.dll /r:System.Web.Extensions.dll `
    (Join-Path $root "WeToolBridge.cs")
if ($LASTEXITCODE -ne 0) { throw "bridge compile failed: $LASTEXITCODE" }
Write-Host "built $out"
