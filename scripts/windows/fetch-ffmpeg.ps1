# Downloads a GPL ffmpeg build (BtbN) into vendor\ffmpeg\ffmpeg.exe
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$Dest = Join-Path $Root "vendor\ffmpeg"
if (Test-Path (Join-Path $Dest "ffmpeg.exe")) { Write-Host "ffmpeg already present"; exit 0 }
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
$Url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
$Zip = Join-Path $env:TEMP "ffmpeg-win64.zip"
$Tmp = Join-Path $env:TEMP "ffmpeg-win64"
Invoke-WebRequest -Uri $Url -OutFile $Zip
if (Test-Path $Tmp) { Remove-Item -Recurse -Force $Tmp }
Expand-Archive -Path $Zip -DestinationPath $Tmp
$Exe = Get-ChildItem -Path $Tmp -Recurse -Filter ffmpeg.exe | Select-Object -First 1
Copy-Item $Exe.FullName (Join-Path $Dest "ffmpeg.exe")
$Lic = Get-ChildItem -Path $Tmp -Recurse -Filter LICENSE.txt | Select-Object -First 1
if ($Lic) { Copy-Item $Lic.FullName (Join-Path $Dest "LICENSE-ffmpeg.txt") }
Write-Host "ffmpeg -> $Dest"
