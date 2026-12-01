<#
.SYNOPSIS
LoomCode: the Loom network harness, built on OpenCode (MIT).
#>
param([Parameter(ValueFromRemainingArguments = $true)] $Rest)

$ErrorActionPreference = "Stop"
$repo = "C:\Users\natsa\Documents\loom-fabric"
$python = Join-Path $repo ".venv\Scripts\python.exe"
$port = 8002

$listening = $false
try {
    $client = New-Object System.Net.Sockets.TcpClient
    $listening = $client.ConnectAsync("127.0.0.1", $port).Wait(800)
    $client.Close()
} catch { $listening = $false }

if (-not $listening) {
    Write-Host "starting Loom gateway on 127.0.0.1:$port ..." -ForegroundColor DarkGray
    $logDir = Join-Path $HOME ".loom\logs"
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    Start-Process -FilePath $python -ArgumentList "-m","uvicorn","loom.gateway.app:app","--host","127.0.0.1","--port","$port" -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDir "loom_gateway.out.log") -RedirectStandardError (Join-Path $logDir "loom_gateway.err.log") | Out-Null
    foreach ($i in 1..30) {
        Start-Sleep -Milliseconds 500
        try {
            $c = New-Object System.Net.Sockets.TcpClient
            if ($c.ConnectAsync("127.0.0.1", $port).Wait(300)) { $c.Close(); $listening = $true; break }
            $c.Close()
        } catch { }
    }
}
if (-not $listening) { throw "Loom gateway did not start on port $port" }

$arguments = @($Rest)
if ($arguments.Count -gt 0 -and $arguments[0] -eq "run" -and -not ($arguments -contains "--agent")) {
    if ($arguments.Count -eq 1) {
        $arguments = @("run", "--agent", "loom")
    } else {
        $arguments = @("run", "--agent", "loom") + $arguments[1..($arguments.Count - 1)]
    }
}
if ($arguments.Count -eq 0) {
    Write-Host "LoomCode" -ForegroundColor Magenta -NoNewline
    Write-Host " - Loom network harness, built on OpenCode (MIT)." -ForegroundColor DarkGray
}

& opencode @arguments
exit $LASTEXITCODE