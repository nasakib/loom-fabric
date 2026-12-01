<#
.SYNOPSIS
Merges the Loom provider into the OpenCode user config.
#>
param(
    [string]$ConfigPath = (Join-Path $HOME ".config\opencode\opencode.json")
)

$ErrorActionPreference = "Stop"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$template = Join-Path $PSScriptRoot "opencode.json"
$python = Join-Path $repo ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Python venv not found at $python" }

$dir = Split-Path -Parent $ConfigPath
New-Item -ItemType Directory -Force -Path $dir | Out-Null
if (Test-Path $ConfigPath) {
    $backup = "$ConfigPath.bak-$(Get-Date -Format yyyyMMdd-HHmmss)"
    Copy-Item $ConfigPath $backup
    Write-Output "backup: $backup"
}

$merge = @'
import json, sys
from pathlib import Path
config_path = Path(sys.argv[1])
template = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
config["$schema"] = template["$schema"]
config["model"] = template["model"]
config["username"] = template.get("username", "Loom")
config["default_agent"] = template.get("default_agent", "loom")
config.setdefault("provider", {})
config["provider"]["loom"] = template["provider"]["loom"]
config.setdefault("agents", {})
config["agents"]["loom"] = template["agents"]["loom"]
config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
print("updated", config_path)
'@

$merge | & $python - $ConfigPath $template
Write-Output "Run: loomcode"