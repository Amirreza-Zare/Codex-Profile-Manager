# Narrow local Python bridge. No downloads or automatic interpreter installation.
function Resolve-ManagerPython {
    $runtime = Join-Path $PSScriptRoot 'runtime\python.exe'
    if (Test-Path -LiteralPath $runtime -PathType Leaf) { return $runtime }
    if ($env:CPM_PYTHON) {
        if (-not [IO.Path]::IsPathRooted($env:CPM_PYTHON) -or -not (Test-Path -LiteralPath $env:CPM_PYTHON -PathType Leaf) -or [IO.Path]::GetFileName($env:CPM_PYTHON) -ine 'python.exe') { throw 'CPM_PYTHON must be the full path of a trusted installed python.exe.' }
        return $env:CPM_PYTHON
    }
    $commands = @(Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue | Where-Object { $_.Path -notlike '*\Microsoft\WindowsApps\python.exe' })
    if (-not $commands.Count) { throw 'Install Python 3.13 or newer from python.org and add it to PATH (or set CPM_PYTHON). No interpreter is downloaded automatically.' }
    return $commands[0].Path
}

function Invoke-ManagerEngine {
    param([Parameter(Mandatory=$true)][string[]]$CommandArgs)
    $runner = Join-Path $script:managerDirectory 'run_manager.py'
    $raw = & $script:pythonExe -I -B $runner --root $root --native-home (Join-Path $env:USERPROFILE '.codex') @CommandArgs
    $code = $LASTEXITCODE
    try { $reply = ($raw -join [Environment]::NewLine) | ConvertFrom-Json }
    catch { throw "The local engine returned an unreadable result (exit $code)." }
    if ($null -eq $reply) { throw 'The local engine did not respond.' }
    if (-not $reply.ok) { throw [string]$reply.error }
    if ($code -ne 0) { throw "The local engine exited with code $code." }
    return $reply.data
}

function Select-V4Profile($label) {
    $entries = @($script:profiles)
    if (-not $entries.Count) { throw 'No profiles are registered.' }
    Write-ConsoleTitle $label
    for ($i=0; $i -lt $entries.Count; $i++) {
        Write-Host ('  [{0}] {1} ({2})' -f ($i+1),(Limit-DisplayText $entries[$i].Name 64),$entries[$i].Mode)
    }
    $answer = ([string](Read-Host '  Profile number, or Enter to return')).Trim()
    if (-not $answer) { return }
    $n = 0
    if (-not [int]::TryParse($answer,[ref]$n) -or $n -lt 1 -or $n -gt $entries.Count) { throw 'Invalid profile number.' }
    return $entries[$n-1]
}
