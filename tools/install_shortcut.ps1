<#
.SYNOPSIS
Creates a desktop shortcut that starts the ClothOS system.

.DESCRIPTION
Points at start.bat in the repository root and runs it in that directory.
Safe to re-run; it overwrites the existing shortcut.
#>
param(
    [string]$Name = "ClothOS",
    [switch]$AllUsers
)

$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root "start.bat"
if (-not (Test-Path -LiteralPath $target)) {
    throw "start.bat not found at $target"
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
$shortcut.Description = "Start ClothOS (dashboard on http://127.0.0.1:8087/)"
$shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,13"
$shortcut.Save()

Write-Output "Created $linkPath"
