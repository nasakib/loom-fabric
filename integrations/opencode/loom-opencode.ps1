<#
.SYNOPSIS
Starts the Loom gateway if needed, then launches OpenCode with the Loom provider.
#>
param([Parameter(ValueFromRemainingArguments = $true)] $Rest)

$ErrorActionPreference = "Stop"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$python = Join-Path $repo ".venv\Scripts\python.exe"
$port = 8002

$listening = $false
try {
    $client = New-Object System.Net.Sockets.TcpClient
    $listening = $client.ConnectAsync("127.0.0.1", $port).Wait(800)
    $client.Close()
} catch { $listening = $false }

if (-not $listening) {
    Write-Output "starting Loom gateway on 127.0.0.1:$port ..."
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

& opencode @Rest
exit $LASTEXITCODE