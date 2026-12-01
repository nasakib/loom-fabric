<#
.SYNOPSIS
Replaces the local Hugging Face token without printing it.
.DESCRIPTION
Prompts for the new token as a secure string, passes it to huggingface_hub
through an environment variable (not argv), clears it, and re-applies the
ACL. Delete the old token on huggingface.co afterwards.
#>
$ErrorActionPreference = "Stop"

$secure = Read-Host -AsSecureString "Paste the new Hugging Face token"
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try { $plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
if (-not $plain) { throw "empty token" }

$env:HF_TOKEN = $plain
try {
    & "C:\Users\natsa\loom-train\.venv\Scripts\python.exe" -c "import os; from huggingface_hub import login; login(token=os.environ['HF_TOKEN'], add_to_git_credential=False)"
} finally {
    Remove-Item Env:HF_TOKEN -ErrorAction SilentlyContinue
    $plain = $null
}

$tokenPath = Join-Path $HOME ".cache\huggingface\token"
if (Test-Path $tokenPath) {
    icacls $tokenPath /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
}
& hf auth whoami
Write-Output "Now delete the old token in Hugging Face settings."