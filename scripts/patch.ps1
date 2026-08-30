# ==============================================================================
# HyperOS FCM Notification Fix - PowerShell Wrapper (Windows)
# ==============================================================================
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir = Split-Path -Parent $ScriptDir
Set-Location $RootDir

if (-not (Get-Command java -ErrorAction SilentlyContinue)) {
    Write-Error "[!] ERROR: Java runtime not found. Please install Java (JDK 17/21)."
    exit 1
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "[!] ERROR: Python 3 runtime not found. Please install Python 3."
    exit 1
}

python scripts/patch.py @args
