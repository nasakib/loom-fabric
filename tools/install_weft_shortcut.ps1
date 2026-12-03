<#
.SYNOPSIS
Creates a desktop shortcut that opens the Weft coding harness.

.DESCRIPTION
Points at scripts\windows\Launch-Weft.bat in the repository and runs it there.
Safe to re-run; it overwrites an existing shortcut.
#>
param(
    [string]$Name = "Weft Harness",
    [switch]$AllUsers
)

$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root "scripts\windows\Launch-Weft.bat"
if (-not (Test-Path -LiteralPath $target)) {
    throw "Launch-Weft.bat not found at $target"
}

$desktop = if ($AllUsers) {
    [Environment]::GetFolderPath("CommonDesktopDirectory")
} else {
    [Environment]::GetFolderPath("Desktop")
}
if (-not $desktop) {
    throw "Could not resolve the desktop folder"
}

$linkPath = Join-Path $desktop "$Name.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($linkPath)
$shortcut.TargetPath = $target
$shortcut.WorkingDirectory = $root
$shortcut.Description = "Open the Weft coding harness (Loom Fabric)"
$shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,13"
$shortcut.Save()

Write-Output "Created $linkPath"
