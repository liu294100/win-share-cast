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
$Ff = Join-Path $Root "vendor\ffmpeg"
if (Test-Path $Ff) { Copy-Item -Recurse $Ff (Join-Path $Stage "ffmpeg") }

$Zip = "$Stage.zip"
if (Test-Path $Zip) { Remove-Item -Force $Zip }
Compress-Archive -Path (Join-Path $Stage "*") -DestinationPath $Zip
Remove-Item -Recurse -Force $Stage
Write-Host "Created $Zip"
