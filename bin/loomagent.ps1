<#
.SYNOPSIS
loomagent: the native Loom harness (Python tool loop).
#>
param([Parameter(ValueFromRemainingArguments = $true)] $Rest)
$repo = "C:\Users\natsa\Documents\loom-fabric"
$env:PYTHONPATH = "$repo;$env:PYTHONPATH"
$env:PYTHONIOENCODING = "utf-8"
& (Join-Path $repo ".venv\Scripts\python.exe") -m loom.harness.cli @Rest
exit $LASTEXITCODE