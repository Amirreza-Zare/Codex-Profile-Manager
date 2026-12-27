$ErrorActionPreference='Stop'
try {
    . (Join-Path $PSScriptRoot 'Public-Menu.ps1')
    $python=Resolve-ManagerPython
    & $python -I -B (Join-Path $PSScriptRoot 'run_tests.py')
    if ($LASTEXITCODE -ne 0) { exit 1 }
    & (Join-Path $PSScriptRoot 'tests\Test-Launcher.ps1')
    & (Join-Path $PSScriptRoot 'tests\Test-Desktop.ps1')
    exit 0
} catch { Write-Host $_.Exception.Message -ForegroundColor Red; exit 1 }
