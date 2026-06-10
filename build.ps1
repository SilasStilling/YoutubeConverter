<#
.SYNOPSIS
    Build the YouTube Converter Windows installer.

.DESCRIPTION
    One command, two stages:
      1. PyInstaller bundles the app (+ bundled ffmpeg/ffprobe) into
         dist\YouTube Converter\.
      2. Inno Setup compiles that into dist\YouTubeConverter-Setup.exe.

    Installs PyInstaller (pip) and Inno Setup (winget) if missing.
    Requires ffmpeg + ffprobe on PATH (winget install Gyan.FFmpeg).

.EXAMPLE
    .\build.ps1
#>

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

# Slim 'essentials' ffmpeg build — keeps the installer small (~50-80 MB) instead
# of bundling a 200+ MB full static build.
$FfmpegUrl = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
$FfmpegStage = Join-Path $root "build_tools\ffmpeg"

function Ensure-Ffmpeg {
    $exe = Join-Path $FfmpegStage "ffmpeg.exe"
    $probe = Join-Path $FfmpegStage "ffprobe.exe"
    if ((Test-Path $exe) -and (Test-Path $probe)) {
        Write-Host "    Using cached slim ffmpeg in build_tools\ffmpeg"
        return
    }
    New-Item -ItemType Directory -Force -Path $FfmpegStage | Out-Null
    $zip = Join-Path $env:TEMP "ffmpeg-essentials.zip"
    $extract = Join-Path $env:TEMP "ffmpeg-extract"
    Write-Host "    Downloading slim ffmpeg (essentials)..."
    Invoke-WebRequest -Uri $FfmpegUrl -OutFile $zip -UseBasicParsing
    if (Test-Path $extract) { Remove-Item $extract -Recurse -Force }
    Expand-Archive -Path $zip -DestinationPath $extract -Force
    $srcFfmpeg = Get-ChildItem $extract -Recurse -Filter ffmpeg.exe | Select-Object -First 1
    $srcProbe = Get-ChildItem $extract -Recurse -Filter ffprobe.exe | Select-Object -First 1
    if (-not $srcFfmpeg -or -not $srcProbe) {
        throw "ffmpeg.exe/ffprobe.exe not found in the downloaded archive."
    }
    Copy-Item $srcFfmpeg.FullName $exe -Force
    Copy-Item $srcProbe.FullName $probe -Force
    Remove-Item $zip -Force -ErrorAction SilentlyContinue
    Remove-Item $extract -Recurse -Force -ErrorAction SilentlyContinue
    $mb = [math]::Round(((Get-Item $exe).Length + (Get-Item $probe).Length) / 1MB, 1)
    Write-Host "    Staged ffmpeg + ffprobe ($mb MB)"
}

function Find-ISCC {
    $cmd = (Get-Command iscc.exe -ErrorAction SilentlyContinue).Source
    if ($cmd) { return $cmd }
    $candidates = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    return $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}

Write-Host "==> Staging slim ffmpeg (downloads once, then cached)..."
Ensure-Ffmpeg

Write-Host "==> Ensuring PyInstaller is installed..."
python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    python -m pip install pyinstaller
    if ($LASTEXITCODE -ne 0) { throw "Failed to install PyInstaller." }
}

Write-Host "==> Building app with PyInstaller (onedir, windowed)..."
python -m PyInstaller --noconfirm --clean youtube_converter.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

Write-Host "==> Locating Inno Setup compiler (ISCC.exe)..."
$iscc = Find-ISCC
if (-not $iscc) {
    Write-Host "    Not found. Installing Inno Setup via winget..."
    winget install --id JRSoftware.InnoSetup -e --silent `
        --accept-package-agreements --accept-source-agreements
    $iscc = Find-ISCC
}
if (-not $iscc) { throw "ISCC.exe not found after install attempt. Install Inno Setup 6 manually." }

Write-Host "==> Compiling installer with: $iscc"
& $iscc "installer\setup.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compile failed." }

$out = Join-Path $root "dist\YouTubeConverter-Setup.exe"
if (-not (Test-Path $out)) { throw "Build finished but installer not found at $out" }

$mb = [math]::Round((Get-Item $out).Length / 1MB, 1)
Write-Host ""
Write-Host "DONE: $out  ($mb MB)" -ForegroundColor Green
