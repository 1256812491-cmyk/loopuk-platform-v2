$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = (Get-Command python -ErrorAction SilentlyContinue).Source

if (-not $python) {
    $bundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    if (Test-Path $bundledPython) {
        $python = $bundledPython
    }
}

if (-not $python) {
    throw "Python 3 was not found. Install Python and try again."
}

Set-Location $root
Write-Host "LoopUK is starting at http://127.0.0.1:4173"
& $python server.py
