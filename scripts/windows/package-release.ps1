param([string]$Version = "")
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
if (-not $Version) {
    $Version = (& python -c "import winsharecast; print(winsharecast.__version__)").Trim()
}
$Exe = Join-Path $Root "dist\WinShareCast.exe"
if (-not (Test-Path $Exe)) { throw "Build output not found: $Exe" }

$Release = Join-Path $Root "release"
$Stage = Join-Path $Release "WinShareCast-$Version-windows-x64"
if (Test-Path $Stage) { Remove-Item -Recurse -Force $Stage }
New-Item -ItemType Directory -Force -Path $Stage | Out-Null

Copy-Item $Exe $Stage
Copy-Item (Join-Path $Root "LICENSE") $Stage
Copy-Item (Join-Path $Root "README.md") $Stage
Copy-Item (Join-Path $Root "THIRD_PARTY.md") $Stage
$Tools = Join-Path $Stage "tools"
New-Item -ItemType Directory -Force -Path $Tools | Out-Null
foreach ($n in "ffmpeg", "mpv", "scrcpy", "uxplay") {
    $src = Join-Path $Root "vendor\$n"
    if (Test-Path $src) { Copy-Item -Recurse $src (Join-Path $Tools $n) }
}
# drop things the app never uses to keep the download small
Get-ChildItem (Join-Path $Tools "mpv") -Include "doc", "installer" -Directory -Recurse -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem $Tools -Recurse -Include "*.bat", "updater*" -File -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue

$Zip = "$Stage.zip"
if (Test-Path $Zip) { Remove-Item -Force $Zip }
Compress-Archive -Path (Join-Path $Stage "*") -DestinationPath $Zip -CompressionLevel Optimal
Remove-Item -Recurse -Force $Stage
Write-Host "Created $Zip"
