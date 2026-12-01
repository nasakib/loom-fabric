<#
.SYNOPSIS
weft: the Weft harness (Loom Fabric native Python tool loop).
#>
$repo = "C:\Users\natsa\Documents\loom-fabric"
$env:PYTHONPATH = "$repo;$env:PYTHONPATH"
$env:PYTHONIOENCODING = "utf-8"
try { $Host.UI.RawUI.WindowTitle = "Weft · Loom Fabric" } catch { }
& (Join-Path $repo ".venv\Scripts\python.exe") -m loom.harness.cli @args
exit $LASTEXITCODE
