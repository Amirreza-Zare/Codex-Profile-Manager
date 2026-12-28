# Use the desktop shell's app identity when the dashboard was opened by a Store app.
param([Parameter(Mandatory=$true)][string]$PythonExe)
$ErrorActionPreference = 'Stop'
$root = Split-Path -LiteralPath $PSScriptRoot
$runner = Join-Path $root 'run_manager.py'
if (-not [IO.Path]::IsPathRooted($PythonExe) -or
    -not (Test-Path -LiteralPath $PythonExe -PathType Leaf) -or
    -not (Test-Path -LiteralPath $runner -PathType Leaf)) { throw 'Missing tray launcher.' }
$shell = (New-Object -ComObject Shell.Application).Windows().Item([UInt32]8).Document.Application
if (-not $shell) { throw 'Desktop shell unavailable.' }
$shell.ShellExecute($PythonExe, ('-I -B "' + $runner + '" auto-watch'), $root, 'open', 0)
