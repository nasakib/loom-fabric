<#
.SYNOPSIS
Runs an unmodified free-code checkout against the local Loom gateway.
#>
param(
    [string]$FreeCodePath = "C:\Users\natsa\Documents\free-code",
    [string]$Prompt,
    [Parameter(ValueFromRemainingArguments = $true)] $Rest
)

$ErrorActionPreference = "Stop"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$python = Join-Path $repo ".venv\Scripts\python.exe"
$port = 8002

if (-not (Test-Path $FreeCodePath)) {
    throw "free-code checkout not found at $FreeCodePath; see integrations/free-code/README.md"
}

$listening = $false
try {
    $client = New-Object System.Net.Sockets.TcpClient
    $listening = $client.ConnectAsync("127.0.0.1", $port).Wait(800)
    $client.Close()
} catch { $listening = $false }
if (-not $listening) {
    $logDir = Join-Path $HOME ".loom\logs"
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    Start-Process -FilePath $python -ArgumentList "-m","uvicorn","loom.gateway.app:app","--host","127.0.0.1","--port","$port" -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDir "loom_gateway.out.log") -RedirectStandardError (Join-Path $logDir "loom_gateway.err.log") | Out-Null
    Start-Sleep -Seconds 3
}

$token = (Get-Content (Join-Path $repo ".loom_master_token") -Raw).Trim()
$env:ANTHROPIC_BASE_URL = "http://127.0.0.1:$port"
$env:ANTHROPIC_API_KEY = $token
$env:ANTHROPIC_AUTH_TOKEN = $token

$candidates = @(
    (Join-Path $FreeCodePath "cli-dev"),
    (Join-Path $FreeCodePath "cli"),
    (Join-Path $FreeCodePath "dist\cli")
)
$binary = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($binary) {
    if ($Prompt) { & $binary --prompt $Prompt @Rest } else { & $binary @Rest }
    exit $LASTEXITCODE
}

$bun = Get-Command bun -ErrorAction SilentlyContinue
if ($bun) {
    Push-Location $FreeCodePath
    try {
        if ($Prompt) { & bun run src/entrypoints/cli.tsx --prompt $Prompt @Rest } else { & bun run src/entrypoints/cli.tsx @Rest }
        exit $LASTEXITCODE
    } finally { Pop-Location }
}

throw "No free-code build found. Run: bun install; bun run build:dev:full"