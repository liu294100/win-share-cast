# Downloads third-party tools into vendor\ (ffmpeg, mpv, scrcpy, UxPlay). All are free/open-source.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$V = Join-Path $Root "vendor"
New-Item -ItemType Directory -Force -Path $V | Out-Null
$Tmp = Join-Path $env:TEMP "wsc-tools"
New-Item -ItemType Directory -Force -Path $Tmp | Out-Null
$Headers = @{ "User-Agent" = "WinShareCast-build" }
if ($env:GITHUB_TOKEN) { $Headers["Authorization"] = "Bearer $env:GITHUB_TOKEN" }

function Get-Asset($Repo, $Pattern) {
    $rel = Invoke-RestMethod -Headers $Headers "https://api.github.com/repos/$Repo/releases/latest"
    $a = $rel.assets | Where-Object { $_.name -match $Pattern } | Select-Object -First 1
    if (-not $a) { throw "No asset matching $Pattern in $Repo" }
    return $a
}
function Download($Url, $Out) { Invoke-WebRequest -Headers $Headers -Uri $Url -OutFile $Out }

# --- ffmpeg (GPL build, includes ffprobe) ---
if (-not (Test-Path "$V\ffmpeg\ffmpeg.exe")) {
    # pinned to a stable release branch: nightly "master" builds change/remove options without notice
    $a = Get-Asset "BtbN/FFmpeg-Builds" "^ffmpeg-n9\.1-latest-win64-gpl-9\.1\.zip$"
    Download $a.browser_download_url "$Tmp\ffmpeg.zip"
    Expand-Archive "$Tmp\ffmpeg.zip" "$Tmp\ffmpeg" -Force
    New-Item -ItemType Directory -Force "$V\ffmpeg" | Out-Null
    foreach ($n in "ffmpeg.exe", "ffprobe.exe") {
        Copy-Item (Get-ChildItem "$Tmp\ffmpeg" -Recurse -Filter $n | Select-Object -First 1).FullName "$V\ffmpeg\$n"
    }
    $lic = Get-ChildItem "$Tmp\ffmpeg" -Recurse -Filter "LICENSE.txt" | Select-Object -First 1
    if ($lic) { Copy-Item $lic.FullName "$V\ffmpeg\LICENSE-ffmpeg.txt" }
}

# --- scrcpy (Apache-2.0): Android mirroring ---
if (-not (Test-Path "$V\scrcpy\scrcpy.exe")) {
    $a = Get-Asset "Genymobile/scrcpy" "^scrcpy-win64-v[\d.]+\.zip$"
    Download $a.browser_download_url "$Tmp\scrcpy.zip"
    Expand-Archive "$Tmp\scrcpy.zip" "$Tmp\scrcpy" -Force
    $dir = (Get-ChildItem "$Tmp\scrcpy" -Directory | Select-Object -First 1).FullName
    New-Item -ItemType Directory -Force "$V\scrcpy" | Out-Null
    Copy-Item "$dir\*" "$V\scrcpy" -Recurse -Force
}

# --- UxPlay (GPL-3.0): iPhone / iPad AirPlay mirroring, prebuilt with GStreamer ---
if (-not (Test-Path "$V\uxplay\bin\uxplay.exe")) {
    $a = Get-Asset "mbologna/uxplay-windows" "^uxplay-windows\.zip$"
    Download $a.browser_download_url "$Tmp\uxplay.zip"
    Expand-Archive "$Tmp\uxplay.zip" "$V\uxplay" -Force
}

# --- mpv (GPL-2.0+): plays what phones cast to this PC ---
if (-not (Test-Path "$V\mpv\mpv.exe")) {
    $a = Get-Asset "shinchiro/mpv-winbuild-cmake" "^mpv-x86_64-\d+-git-[0-9a-f]+\.7z$"
    Download $a.browser_download_url "$Tmp\mpv.7z"
    New-Item -ItemType Directory -Force "$V\mpv" | Out-Null
    tar -xf "$Tmp\mpv.7z" -C "$V\mpv"
    if ($LASTEXITCODE -ne 0) { throw "failed to extract mpv" }
}
Get-ChildItem $V | ForEach-Object { Write-Host "vendor\$($_.Name)" }
