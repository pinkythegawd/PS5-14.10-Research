# zetaHEN payload builder (Windows, no Docker)
# Toolchain: ps5-payload-sdk v0.50 (auto-downloaded on first run) + mainline
# CMake + LLVM clang (installed once via winget if missing).
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\build-zetahen.ps1 -Fw 1410
#   powershell -ExecutionPolicy Bypass -File .\build-zetahen.ps1 -Fw 1400
#
# Output: zetaHEN.bin (payload ELF, etaHEN convention)
#   ship: .\send_payload.ps1 -Payload .\zetaHEN.bin -IP <console-ip> -Port 9021
#   or drop into ..\host\www\payload\ for console hot-load

param([int]$Fw = 1410)

$ErrorActionPreference = "Stop"
$src        = Join-Path $PSScriptRoot "source"
$sdkZip     = "https://github.com/ps5-payload-dev/sdk/releases/download/v0.50/ps5-payload-sdk.zip"
$defaultSdk = Join-Path $env:USERPROFILE "ps5-payload-sdk"
$sdk        = Join-Path $defaultSdk "ps5-payload-sdk"
if (-not (Test-Path (Join-Path $sdk "win"))) {
    Write-Host "SDK not found at $sdk - run the build once with internet to auto-download," -ForegroundColor Red
    Write-Host "or extract ps5-payload-sdk.zip there manually." -ForegroundColor Red
    exit 1
}
Write-Host "=== zetaHEN builder (fw $Fw) ===" -ForegroundColor Cyan
Write-Host "SDK: $sdk" -ForegroundColor Green

# --- prerequisite check ---------------------------------------------------------
$missing = @()
foreach ($t in @("cmake", "clang")) {
    if (-not (Get-Command $t -ErrorAction SilentlyContinue)) { $missing += $t }
}
if ($missing.Count -gt 0) {
    Write-Host ""
    Write-Host "Missing tools: $($missing -join ', ')" -ForegroundColor Red
    Write-Host "Install them once (admin PowerShell or any terminal):" -ForegroundColor Yellow
    Write-Host "  winget install Kitware.CMake"
    Write-Host "  winget install LLVM.LLVM -v 18.1.8    <- MUST be LLVM 18 (SDK requirement)"
    Write-Host "Then open a NEW terminal (PATH refresh) and rerun this script." -ForegroundColor Yellow
    exit 1
}

# clang must be 18.x (newer LLVM drivers auto-link the CRT and break the SDK)
$clangVer = (clang --version 2>&1 | Select-Object -First 1)
if ($clangVer -notmatch "clang version 18\.") {
    Write-Host ""
    Write-Host "WARNING: $clangVer" -ForegroundColor Red
    Write-Host "The ps5-payload-sdk requires LLVM/clang 18.x." -ForegroundColor Yellow
    Write-Host "Newer LLVM (19+) breaks linking with: 'duplicate symbol payload_exit'."
    Write-Host "Fix:  winget uninstall LLVM.LLVM ; winget install LLVM.LLVM -v 18.1.8"
    exit 1
}
Write-Host "clang: $clangVer" -ForegroundColor Green

# --- SDK lib inventory (writes into the project so the agent can read it) -----
$tl = Join-Path $sdk "target\lib"
$hb = Join-Path $sdk "target\user\homebrew\lib"
$inv = Join-Path $PSScriptRoot "lib-check.txt"
$lines = @()
foreach ($dir in @($tl, $hb)) {
    if (Test-Path $dir) {
        $lines += "SDK lib dir: $dir"
        $lines += (Get-ChildItem $dir | ForEach-Object { "  " + $_.Name })
        $lines += ""
    } else {
        $lines += "SDK lib dir MISSING: $dir"
    }
}
$lines | Out-File $inv -Encoding utf8
Write-Host "SDK lib inventory -> lib-check.txt" -ForegroundColor Green

# SDK's win wrappers find their own paths; put ninja + lld on PATH too
$env:PATH = "$(Join-Path $sdk 'win');$env:PATH"
$env:PS5_PAYLOAD_SDK = $sdk

# --- configure --------------------------------------------------------------------
# Embedded payload slots: the daemon incbins four ELFs from daemon/assets,
# and the util daemon incbins elfldr.elf from util/assets. shellui.elf +
# fps_elf.elf are produced by this build; the rest are external (not in
# upstream git). Stub missing ones as empty files so the build links; drop
# real ELFs there to embed them.
$assets = Join-Path $src "daemon\assets"
New-Item -ItemType Directory -Force -Path $assets | Out-Null
foreach ($stub in @("ps5debug.elf", "ps5-app-dumper.elf")) {
    $p = Join-Path $assets $stub
    if (-not (Test-Path $p)) { New-Item -ItemType File -Path $p -Force | Out-Null
        Write-Host "Stubbed (empty): daemon/assets/$stub" -ForegroundColor Yellow }
}
$uassets = Join-Path $src "util\assets"
New-Item -ItemType Directory -Force -Path $uassets | Out-Null
$elfldr = Join-Path $uassets "elfldr.elf"
if (-not (Test-Path $elfldr)) { New-Item -ItemType File -Path $elfldr -Force | Out-Null
    Write-Host "Stubbed (empty): util/assets/elfldr.elf" -ForegroundColor Yellow }

# bootstrapper embedded assets: kstuff comes from the repo (source/lib/kstuff.bin),
# hen.bin is the Byepervisor payload (built separately upstream) - empty stub.
$bassets = Join-Path $src "bootstrapper\assets"
New-Item -ItemType Directory -Force -Path $bassets | Out-Null
$kstuff = Join-Path $bassets "kstuff.elf"
$repoKstuff = Join-Path $src "lib\kstuff.bin"
if (-not (Test-Path $kstuff) -and (Test-Path $repoKstuff)) {
    Copy-Item $repoKstuff $kstuff
    Write-Host "Placed: bootstrapper/assets/kstuff.elf (from source/lib/kstuff.bin)" -ForegroundColor Yellow
} elseif (-not (Test-Path $kstuff)) {
    New-Item -ItemType File -Path $kstuff -Force | Out-Null
    Write-Host "Stubbed (empty): bootstrapper/assets/kstuff.elf" -ForegroundColor Yellow
}
$hen = Join-Path $src "bootstrapper\Byepervisor\hen\hen.bin"
if (-not (Test-Path $hen)) {
    New-Item -ItemType Directory -Force -Path (Split-Path $hen) | Out-Null
    New-Item -ItemType File -Path $hen -Force | Out-Null
    Write-Host "Stubbed (empty): bootstrapper/Byepervisor/hen/hen.bin" -ForegroundColor Yellow
}

Push-Location $src
Write-Host "Configuring (fw $Fw)..." -ForegroundColor Yellow
& "$sdk\win\prospero-cmake.cmd" -S . -B build -DV_FW=$Fw
if ($LASTEXITCODE -ne 0) { Pop-Location; Write-Host "configure failed - paste this output to the agent" -ForegroundColor Red; exit 1 }

# --- compile -----------------------------------------------------------------------
Write-Host "Compiling..." -ForegroundColor Yellow
& "$sdk\win\prospero-cmake.cmd" --build build --parallel
$buildOk = ($LASTEXITCODE -eq 0)
Pop-Location

# --- collect the payload ----------------------------------------------------------
if ($buildOk) {
    # etaHEN.elf (unpacker target) is the final COMBINED payload - bootstrapper
    # + unpacker + daemon, the true equivalent of the shipped etaHEN.bin.
    # Fall back to daemon.elf (standalone daemon) if the bundle is missing.
    $finalElf = Get-ChildItem -Path $src -Recurse -Filter "etaHEN.elf" | Select-Object -First 1
    $label = "etaHEN.elf (combined)"
    if (-not $finalElf) {
        $finalElf = Get-ChildItem -Path $src -Recurse -Filter "daemon.elf" | Select-Object -First 1
        $label = "daemon.elf (standalone)"
    }
    if ($finalElf) {
        $out = Join-Path $PSScriptRoot "zetaHEN.bin"
        Copy-Item $finalElf.FullName $out -Force
        Write-Host ""
        Write-Host "Built: $out  [$label]" -ForegroundColor Green
        Write-Host "  ship: .\send_payload.ps1 -Payload `"$out`" -IP <console-ip> -Port 9021"
        Write-Host "  or drop into ..\host\www\payload\ for console hot-load"
    } else {
        Write-Host "Build finished but no payload elf found - check log above." -ForegroundColor Red
    }
} else {
    Write-Host "Compile errors - paste the first ~30 error lines to the agent." -ForegroundColor Red
}
