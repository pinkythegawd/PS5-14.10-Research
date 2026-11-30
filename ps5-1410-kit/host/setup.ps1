# PS5 14.10 WebKit Kit - one-time setup (Windows)
# Run from PowerShell:  .\setup.ps1            (downloads everything, needs admin)
#                       .\setup.ps1 -SkipDownloads   (firewall only)
#
# What it does:
#   1. self-elevates to Administrator
#   2. opens Windows Firewall inbound for DNS (UDP 53) and HTTP (TCP 80/8080)
#      - without this the PS5 gets NO answer from this PC, falls back to the
#        secondary DNS (8.8.8.8) and loads the REAL PlayStation user guide
#   3. verifies Python 3 is available
#   4. downloads the Relapse exploit files + etaHEN.bin (optional, the older
#      13.60 lane - NOT part of the 14.10 WebKit chain, kept as a fallback)

param([switch]$SkipDownloads)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

# --- self-elevate ------------------------------------------------------------
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "Relaunching as Administrator..." -ForegroundColor Yellow
    Start-Process powershell -Verb RunAs -ArgumentList "-ExecutionPolicy","Bypass","-File",$MyInvocation.MyCommand.Path
    exit
}

Write-Host "=== PS5 14.10 WebKit Kit - Setup ===" -ForegroundColor Cyan
Write-Host ""

# --- [1/4] firewall -----------------------------------------------------------
Write-Host "[1/4] Opening firewall (DNS UDP 53, HTTP TCP 80/8080)..." -ForegroundColor Yellow
$rules = @(
    @{Name="PS5 Kit - DNS In (UDP 53)";   Proto="UDP"; Port=53},
    @{Name="PS5 Kit - HTTP In (TCP 80)";  Proto="TCP"; Port=80},
    @{Name="PS5 Kit - HTTPS In (TCP 443)"; Proto="TCP"; Port=443},
    @{Name="PS5 Kit - HTTP In (TCP 8080)"; Proto="TCP"; Port=8080}
)
foreach ($r in $rules) {
    $existing = Get-NetFirewallRule -DisplayName $r.Name -ErrorAction SilentlyContinue
    if (-not $existing) {
        New-NetFirewallRule -DisplayName $r.Name -Direction Inbound -Protocol $r.Proto -LocalPort $r.Port -Action Allow -Profile Any | Out-Null
        Write-Host "  + $($r.Name)" -ForegroundColor Green
    } else {
        Write-Host "  = $($r.Name) (already present)"
    }
}

# --- [2/4] python ---------------------------------------------------------------
Write-Host "[2/4] Checking Python..." -ForegroundColor Yellow
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if ($py) {
    Write-Host "  Python found: $($py.Source)" -ForegroundColor Green
} else {
    Write-Host "  WARNING: Python 3 not found. Install from https://python.org and re-run." -ForegroundColor Red
}

# --- [3/4] downloads ------------------------------------------------------------
$webRoot = Join-Path $root "www"
if (-not $SkipDownloads) {
    Write-Host "[3/4] Downloading optional payloads (Relapse + etaHEN)..." -ForegroundColor Yellow

    $relapseDir = Join-Path $webRoot "relapse"
    New-Item -ItemType Directory -Force -Path $relapseDir | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $relapseDir "src\utils") | Out-Null
    $relapseRepo = "https://raw.githubusercontent.com/ntfargo/Relapse-Exploit/main"
    foreach ($file in @("src/main.js","src/rop.js","src/utils/syscalls.js","src/firmware.js","src/site.js","launch.css","diagnostics.js")) {
        $dest = Join-Path $relapseDir ($file -replace "/", "\")
        Write-Host "  Downloading $file..."
        try { Invoke-WebRequest -Uri "$relapseRepo/$file" -OutFile $dest -UseBasicParsing }
        catch { Write-Host "  WARNING: $file failed ($($_.Exception.Message)). Manual: https://github.com/ntfargo/Relapse-Exploit" -ForegroundColor Red }
    }

    $etahenDir = Join-Path $webRoot "etahen"
    New-Item -ItemType Directory -Force -Path $etahenDir | Out-Null
    Write-Host "  Downloading etaHEN.bin..."
    try { Invoke-WebRequest -Uri "https://github.com/LightningMods/etaHEN/releases/latest/download/etaHEN.bin" -OutFile (Join-Path $etahenDir "etaHEN.bin") -UseBasicParsing }
    catch { Write-Host "  WARNING: etaHEN.bin failed. Manual: https://github.com/LightningMods/etaHEN/releases" -ForegroundColor Red }
} else {
    Write-Host "[3/4] Skipping downloads (-SkipDownloads)" -ForegroundColor Yellow
}

# --- [4/4] summary ---------------------------------------------------------------
Write-Host "[4/4] Detecting server IP..." -ForegroundColor Yellow
$ip = (Get-NetIPAddress -AddressFamily IPv4 -PrefixOrigin Dhcp,Manual -ErrorAction SilentlyContinue |
       Where-Object { $_.IPAddress -notlike "169.254*" -and $_.IPAddress -ne "127.0.0.1" } |
       Select-Object -First 1).IPAddress
if (-not $ip) { $ip = "<YOUR-PC-IP>" }

Write-Host ""
Write-Host "=== Setup complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "Server IP detected: $ip" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Start the host:"
Write-Host "       cd `"$root`""
Write-Host "       python server.py --ip $ip"
Write-Host ""
Write-Host "  2. PS5 network settings (DNS Settings: Manual):"
Write-Host "       Primary DNS  : $ip"
Write-Host "       Secondary DNS: $ip   <-- SAME AS PRIMARY so the console can"
Write-Host "                                    never fall back to a real resolver"
Write-Host ""
Write-Host "  3. Restart the PS5 once (clears its DNS cache), then open"
Write-Host "     Settings > User's Guide / Helpful Info -> exploit page loads."
Write-Host ""
Write-Host "  If you still see the real user guide:"
Write-Host "    - check this PC's firewall actually allows UDP 53 (see rules above)"
Write-Host "    - make sure no other DNS server / Pi-hole / antivirus DNS proxy"
Write-Host "      is bound to port 53 on this PC"
Write-Host "    - run:  .\setup.ps1   then   python server.py   and watch the [dns]"
Write-Host "      log lines - if NOTHING is logged when the PS5 opens the guide,"
Write-Host "      the console is not reaching this DNS (firewall/router issue)."
