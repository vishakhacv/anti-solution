param(
    [string]$ClamAvSource = "C:\Program Files\ClamAV"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BundleDir = Join-Path $ProjectRoot "clamav_runtime"

if (-not (Test-Path -LiteralPath $ClamAvSource)) {
    throw "ClamAV source folder was not found: $ClamAvSource"
}

if (-not (Test-Path -LiteralPath $BundleDir)) {
    New-Item -ItemType Directory -Path $BundleDir | Out-Null
}

$runtimeFiles = @(
    "*.exe",
    "*.dll",
    "*.conf",
    "COPYING.txt",
    "README.md",
    "NEWS.md"
)

foreach ($pattern in $runtimeFiles) {
    Copy-Item -Path (Join-Path $ClamAvSource $pattern) -Destination $BundleDir -Force -ErrorAction SilentlyContinue
}

foreach ($folder in @("database", "certs")) {
    $source = Join-Path $ClamAvSource $folder
    if (Test-Path -LiteralPath $source) {
        Copy-Item -LiteralPath $source -Destination $BundleDir -Recurse -Force
    }
}

python -m PyInstaller --clean --noconfirm (Join-Path $ProjectRoot "anti-solution.spec")

Write-Host ""
Write-Host "Package created at:"
Write-Host (Join-Path $ProjectRoot "dist\anti-solution")
Write-Host ""
Write-Host "Run this packaged app with:"
Write-Host (Join-Path $ProjectRoot "dist\anti-solution\anti-solution.exe")
