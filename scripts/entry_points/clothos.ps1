# Canonical ClothOS launcher for PowerShell.
#
# Equivalent to `python -m loom.cli.main`. Use this from PowerShell scripts
# and Windows Task Scheduler. The repository-root directory contains a
# Start-ClothOS-System.ps1 that is richer than this thin launcher; use it
# for full startup orchestration; use THIS file for plain "start the CLI"
# entry points.

[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CliArgs
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..\")
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"

$env:PYTHONHOME = ""
$env:PYTHONPATH = $RepoRoot
$env:VIRTUAL_ENV = ""
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"

if (-not (Test-Path $PythonExe)) {
    $PythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $PythonExe) {
        throw "python.exe not found. Activate the project's .venv or install Python 3.10+."
    }
}

Push-Location $RepoRoot
try {
    & $PythonExe -m loom.cli.main @CliArgs
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
