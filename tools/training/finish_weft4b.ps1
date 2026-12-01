<#
.SYNOPSIS
Waits for the QLoRA run, evaluates base vs adapter, and promotes only if the gate passes.
#>
param(
    [int]$TrainPid = 38468,
    [string]$Adapter = "out\weft-4b-v2",
    [string]$Base = "base\Qwen3-4B-Instruct-2507",
    [string]$Data = "data_mix\eval.jsonl",
    [int]$TimeoutMinutes = 300
)

$ErrorActionPreference = "Stop"
$root = "C:\Users\natsa\loom-train"
Set-Location $root
$log = Join-Path $root "finish-weft4b.log"
function Log($message) {
    $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $message
    Write-Output $line
    Add-Content -Path $log -Value $line
}

Log "waiting for training pid $TrainPid (timeout ${TimeoutMinutes}m)"
$deadline = (Get-Date).AddMinutes($TimeoutMinutes)
while (Get-Process -Id $TrainPid -ErrorAction SilentlyContinue) {
    if ((Get-Date) -gt $deadline) { Log "timeout waiting for training"; exit 3 }
    Start-Sleep -Seconds 20
}
Start-Sleep -Seconds 10

$adapterDir = Join-Path $root $Adapter
if (-not (Test-Path (Join-Path $adapterDir "adapter_config.json"))) {
    Log "no adapter at $adapterDir; training may have failed"
    exit 4
}
Log "adapter found: $adapterDir"

$env:PYTHONPATH = $root
& "$root\.venv\Scripts\python.exe" eval_weft.py --base (Join-Path $root $Base) --adapter $adapterDir --data (Join-Path $root $Data) --out (Join-Path $root "promotion.json")
$gateCode = $LASTEXITCODE
$report = Get-Content (Join-Path $root "promotion.json") -Raw | ConvertFrom-Json
$passed = [bool]$report.gate.passed
Log ("gate passed=" + $passed + " loss_ok=" + $report.gate.loss_ok + " tool_ok=" + $report.gate.tool_ok)

if ($passed) {
    & "$root\.venv\Scripts\python.exe" export_model.py --adapter $adapterDir --name weft-4b --quantize q4_K_M
    Log "exported weft-4b"
} else {
    & "$root\.venv\Scripts\python.exe" export_model.py --adapter $adapterDir --name weft-4b-candidate --quantize q4_K_M
    Log "exported weft-4b-candidate (not promoted)"
}

$report | Add-Member -NotePropertyName promoted -NotePropertyValue $passed -Force
$report | Add-Member -NotePropertyName finished -NotePropertyValue (Get-Date).ToString("o") -Force
$report | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $root "promotion-report.json")
Log "done"