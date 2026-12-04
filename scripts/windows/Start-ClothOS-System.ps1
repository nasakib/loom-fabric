<#
.SYNOPSIS
    ClothOS Sovereign System Starter (single canonical entry point).

.DESCRIPTION
    Idempotently starts Ollama (:11434) and the ClothOS Unified Command Center
    (:8087), waits for /api/health, and optionally opens the browser.

    This is the one startup path for Windows: start.bat is a thin wrapper for
    double-click use, and Start-ClothOS-System.ps1 keeps working for existing
    shortcuts, scheduled tasks, and autostart entries.
#>
[CmdletBinding()]
param(
    [switch]$Restart,
    [switch]$NoBrowser,
    [switch]$Silent,
    [switch]$NoOllama
)

$ErrorActionPreference = "SilentlyContinue"

# Resolve the repository root whether this script is run from the repo root or
# from its canonical home in scripts/windows/.
$RepoRoot = $PSScriptRoot
$probe = $PSScriptRoot
for ($i = 0; $i -lt 4; $i++) {
    if (Test-Path (Join-Path $probe "pyproject.toml")) { $RepoRoot = $probe; break }
    $parent = Split-Path $probe -Parent
    if (-not $parent -or $parent -eq $probe) { break }
    $probe = $parent
}
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$LogDir = Join-Path $RepoRoot "logs"
$OutLog = Join-Path $LogDir "dashboard.out.log"
$ErrLog = Join-Path $LogDir "dashboard.err.log"
$OllamaExe = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$TokenFile = Join-Path $RepoRoot ".loom_master_token"

if (-not $Silent) {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "  CLOTHOS SOVEREIGN SYSTEM  (Unified Port :8087)" -ForegroundColor Green
    Write-Host "============================================================" -ForegroundColor Cyan
}

Remove-Item Env:PYTHONHOME -ErrorAction SilentlyContinue
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"

function Test-Port([int]$Port, [string]$HostAddr = "127.0.0.1") {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect($HostAddr, $Port, $null, $null)
        $ok = $iar.AsyncWaitHandle.WaitOne(400, $false) -and $client.Connected
        return $ok
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

function Wait-Healthy([int]$Seconds = 60) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-RestMethod -Uri "http://127.0.0.1:8087/api/health" -TimeoutSec 2
            if ($resp.status -eq "ONLINE") { return $true }
        } catch { }
        Start-Sleep -Milliseconds 750
    }
    return $false
}

if (-not (Test-Path $PythonExe)) {
    Write-Host "[!] Python venv missing at $PythonExe" -ForegroundColor Red
    Write-Host "    Run .\Install-ClothOS.bat first." -ForegroundColor Yellow
    exit 1
}

$token = [Environment]::GetEnvironmentVariable("LOOM_MASTER_TOKEN", "User")
if (-not $token) { $token = $env:LOOM_MASTER_TOKEN }
if (-not $token -and (Test-Path $TokenFile)) {
    $token = (Get-Content $TokenFile -Raw).Trim()
}
if (-not $token) {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $token = [Convert]::ToBase64String($bytes).Replace("+", "-").Replace("/", "_").TrimEnd("=")
    Set-Content -Path $TokenFile -Value $token -Encoding ascii -NoNewline
    if (-not $Silent) { Write-Host "[*] Generated local fabric token ($TokenFile)" -ForegroundColor DarkYellow }
}
$env:LOOM_MASTER_TOKEN = $token

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

if ($Restart -and (Test-Port 8087)) {
    $listener = Get-NetTCPConnection -LocalPort 8087 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        if (-not $Silent) { Write-Host "[*] Restarting ClothOS server (PID $($listener.OwningProcess))..." -ForegroundColor Yellow }
        Stop-Process -Id $listener.OwningProcess -Force
        for ($i = 0; $i -lt 20 -and (Test-Port 8087); $i++) { Start-Sleep -Milliseconds 250 }
    }
}

if (-not $NoOllama) {
    if (Test-Port 11434) {
        if (-not $Silent) { Write-Host "[OK] Ollama (:11434) already active." -ForegroundColor Green }
    } elseif (Test-Path $OllamaExe) {
        if (-not $Silent) { Write-Host "[*] Starting Ollama (:11434)..." -ForegroundColor Yellow }
        Start-Process -FilePath $OllamaExe -ArgumentList "serve" -WindowStyle Hidden
    } elseif (-not $Silent) {
        Write-Host "[!] Ollama not installed (skipping)" -ForegroundColor DarkYellow
    }
}

if (Test-Port 8087) {
    if (-not $Silent) { Write-Host "[OK] ClothOS server (:8087) already active." -ForegroundColor Green }
} else {
    if (-not $Silent) { Write-Host "[*] Starting ClothOS server (:8087)..." -ForegroundColor Yellow }
    $uvicornArgs = @("-m", "uvicorn", "loom.fabric.dashboard_server:app", "--host", "0.0.0.0", "--port", "8087")
    Start-Process -FilePath $PythonExe -ArgumentList $uvicornArgs -WorkingDirectory $RepoRoot -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog -WindowStyle Hidden | Out-Null

    if (Wait-Healthy 60) {
        if (-not $Silent) { Write-Host "[OK] ClothOS server (:8087) is ONLINE." -ForegroundColor Green }
    } else {
        Write-Host "[!] Server did not become healthy; see $ErrLog" -ForegroundColor Red
        exit 1
    }
}

if (-not $NoBrowser -and -not $Silent) {
    Write-Host "[*] Opening http://127.0.0.1:8087/ ..." -ForegroundColor Cyan
    Start-Process "http://127.0.0.1:8087/"
}
