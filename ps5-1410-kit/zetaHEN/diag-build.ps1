# zetaHEN build diagnostic - captures what the build script needs to see.
# Run:  powershell -ExecutionPolicy Bypass -File .\diag-build.ps1
# Output: diag-report.txt (next to this script) - send/paste that to the agent.

param([string]$Sdk = "$env:USERPROFILE\ps5-payload-sdk\ps5-payload-sdk")

$ErrorActionPreference = "Continue"
$report = Join-Path $PSScriptRoot "diag-report.txt"
"" | Out-File $report

function Log($msg) {
    Write-Host $msg
    Add-Content $report $msg
}

Log "=== zetaHEN build diag $(Get-Date) ==="
Log "SDK: $Sdk"
Log "SDK exists: $(Test-Path $Sdk)"

if (Test-Path $Sdk) {
    Log "--- SDK root ---"
    Get-ChildItem $Sdk | ForEach-Object { Log ("  " + $_.Name) }

    $bin = Join-Path $Sdk "bin"
    Log "--- SDK bin ---"
    if (Test-Path $bin) {
        Get-ChildItem $bin | ForEach-Object { Log ("  " + $_.Name + "  (" + $_.Length + " bytes)") }
    } else { Log "  (no bin dir)" }

    Log "--- cmake dir ---"
    $cm = Join-Path $Sdk "cmake"
    if (Test-Path $cm) { Get-ChildItem $cm -Recurse | ForEach-Object { Log ("  " + $_.FullName.Replace($Sdk,'')) } }
    else { Log "  (no cmake dir)" }

    # toolchain file check (CMakePresets expects ${env:PS5SDK}/cmake/toolchain-ps5.cmake)
    Log "toolchain-ps5.cmake exists: $(Test-Path (Join-Path $Sdk 'cmake\toolchain-ps5.cmake'))"

    Log "--- toolchain-ps5.cmake anywhere in SDK ---"
    Get-ChildItem $Sdk -Recurse -Filter "toolchain-ps5.cmake" -ErrorAction SilentlyContinue |
        ForEach-Object { Log ("  " + $_.FullName.Replace($Sdk,'')) }

    Log "--- windows executables (.exe) anywhere in SDK ---"
    Get-ChildItem $Sdk -Recurse -Include "*.exe" -File -ErrorAction SilentlyContinue |
        Select-Object -First 40 |
        ForEach-Object { Log ("  " + $_.FullName.Replace($Sdk,'')) }

    Log "--- win dir (top level) ---"
    $win = Join-Path $Sdk "win"
    if (Test-Path $win) { Get-ChildItem $win | ForEach-Object { Log ("  " + $_.Name) } } else { Log "  (none)" }

    Log "--- toolchain dir (top level) ---"
    $tc = Join-Path $Sdk "toolchain"
    if (Test-Path $tc) { Get-ChildItem $tc | ForEach-Object { Log ("  " + $_.Name) } } else { Log "  (none)" }

    Log "--- content of bin/prospero-cmake (wrapper script) ---"
    $pc = Join-Path $Sdk "bin\prospero-cmake"
    if (Test-Path $pc) { Get-Content $pc | ForEach-Object { Log ("  | " + $_) } }

    Log "--- content of win wrappers ---"
    foreach ($w in @("prospero-cmake.cmd", "prospero-clang.cmd", "prospero-clang++.cmd", "prospero-deploy.cmd")) {
        $wp = Join-Path $Sdk "win\$w"
        if (Test-Path $wp) {
            Log "  [$w]"
            Get-Content $wp | ForEach-Object { Log ("  | " + $_) }
        }
    }

    Log "--- required tools on PATH ---"
    foreach ($t in @("cmake", "ninja", "clang", "clang++", "llvm-ar")) {
        $cmd = Get-Command $t -ErrorAction SilentlyContinue
        Log ("  " + $t + " -> " + $(if ($cmd) { $cmd.Source } else { "NOT FOUND" }))
    }
}

# try configure with FULL output capture
Log "--- configure attempt ---"
$env:PS5SDK   = $Sdk
$env:PS5_PAYLOAD_SDK = $Sdk
$env:PATH = "$Sdk\bin;$env:PATH"

$cmakeExe = Join-Path $Sdk "bin\prospero-cmake.exe"
if (-not (Test-Path $cmakeExe)) { $cmakeExe = Join-Path $Sdk "bin\prospero-cmake" }
Log "using cmake exe: $cmakeExe (exists: $(Test-Path $cmakeExe))"

Push-Location (Join-Path $PSScriptRoot "source")
& $cmakeExe --preset ps5-base 2>&1 | ForEach-Object { Log ("  | " + $_) }
Log "configure exit code: $LASTEXITCODE"
Pop-Location

Log "=== end diag ==="
Write-Host ""
Write-Host "Report written to: $report" -ForegroundColor Green
