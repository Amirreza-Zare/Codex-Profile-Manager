# Local memory controls. No automatic process termination.
function Stop-BackgroundProfile($entry, $identity, $activity='idle') {
    if ($identity -cnotmatch '^[0-9a-f]{64}$') { throw 'Refresh profile status before stopping.' }
    $mutex = [System.Threading.Mutex]::new($false, ('Local\CodexProfileManager.Launch.' + $entry.Id.ToLowerInvariant()))
    $locked = $false
    try {
        try { $locked = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $locked = $true }
        if (-not $locked) { throw 'Another action is running for this profile. Retry shortly.' }
        $null = Invoke-ManagerEngine -CommandArgs @('manageable','--profile',$entry.Id)
        $command = @('stop-background','--profile',$entry.Id,'--expected',$identity)
        if ($activity -in 'busy','unknown') { $command += @('--acknowledge',$activity) }
        Invoke-ManagerEngine -CommandArgs $command
    } finally {
        if ($locked) { $mutex.ReleaseMutex() }
        $mutex.Dispose()
    }
}

function Show-BackgroundStop($snapshot) {
    $entry = Select-V4Profile 'STOP BACKGROUND PROFILE'
    if (-not $entry) { return }
    $row = $snapshot.profiles | Where-Object { $_.id -ceq $entry.Id }
    if ($row.partial -or (-not $row.cleanup_only -and ($row.state -ne 'background' -or $row.roots -ne 1))) {
        throw 'Only a verified background profile can be stopped. Close the window and refresh first.'
    }
    Write-Host "Stop '$($entry.Name)' and its $($row.count) verified processes? Unfinished work can be lost." -ForegroundColor Yellow
    if ($row.activity -eq 'busy') { Write-Host 'A chat, queued task or goal appears to be active. Wait for it to finish.' -ForegroundColor Red }
    if ($row.activity -eq 'unknown') { Write-Host 'Activity could not be verified. Stopping may interrupt a task.' -ForegroundColor Red }
    if ((Read-Host 'Type STOP to confirm') -cne 'STOP') { return }
    $result = Stop-BackgroundProfile $entry $row.identity $row.activity
    Write-Host "Confirmed exit of $($result.exited) processes." -ForegroundColor Green
}

function Get-MemoryDashboard {
    try { return (Invoke-ManagerEngine -CommandArgs @('memory-report')) }
    catch { Write-Host "Memory unavailable: $($_.Exception.Message)" -ForegroundColor Yellow; return $null }
}

function Show-MemoryBoost {
    $entry = Select-V4Profile 'MEMORY BOOST - Choose a profile'
    if (-not $entry) { return }
    Write-Host 'Boost trims the working set, not private allocations. This can temporarily slow the selected profile.' -ForegroundColor Yellow
    Write-Host 'No Codex process is closed. App servers and unrelated applications are not trimmed.' -ForegroundColor DarkGray
    if ((Read-Host 'Apply this one-time Boost? [y/N]') -ine 'y') { return }
    $result = Invoke-ManagerEngine -CommandArgs @('memory-boost','--profile',$entry.Id)
    Write-Host ("Trimmed {0} process(es), skipped {1}; measured working set {2} -> {3} MiB immediately." -f $result.trimmed,$result.skipped,(Format-MemoryMiB $result.before),(Format-MemoryMiB $result.after)) -ForegroundColor Cyan
    Write-Host 'Memory can grow again when those pages are used. This is not a permanent leak fix.' -ForegroundColor Yellow
}

function Show-MemoryWatch {
    if ([Console]::IsInputRedirected) { throw 'Memory Watch needs an interactive console.' }
    & $script:pythonExe -I -B (Join-Path $script:managerDirectory 'run_manager.py') watch --root $root --native-home (Join-Path $env:USERPROFILE '.codex')
    if ($LASTEXITCODE -ne 0) { throw 'Memory Watch could not complete.' }
}

function Request-ProfileWindowClose($entry, $expected) {
    # Graceful window close first. Check the same process, creation time, and profile again.
    $rows = @(Get-ProfileDesktopProcesses $entry)
    if ($rows.Count -eq 0) { return }
    if ($rows.Count -ne 1 -or -not (Test-SameProfileProcess $expected $rows[0])) { throw 'Profile processes changed. Nothing was closed.' }
    $process = Get-VerifiedDesktopProcess $rows[0]
    try {
        $process.Refresh()
        if ($process.MainWindowHandle -ne [IntPtr]::Zero) {
            $null = $process.CloseMainWindow()
            $null = $process.WaitForExit(5000)
        }
    } finally { $process.Dispose() }
}

function Close-SelectedProfile($entry, [bool]$restart) {
    # The same per-profile mutex used by the shortcut prevents manager-managed concurrent launches.
    $mutex = [System.Threading.Mutex]::new($false, ('Local\CodexProfileManager.Launch.' + $entry.Id.ToLowerInvariant()))
    $locked = $false
    try {
        try { $locked = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $locked = $true }
        if (-not $locked) { throw 'This profile is already being opened. Try again shortly.' }
        $null = Invoke-ManagerEngine -CommandArgs @('manageable','--profile',$entry.Id)
        $snapshot = Get-ProfileProcessSnapshot $entry
        $rows = @($snapshot.processes)
        if ($rows.Count -gt 1) { throw 'Multiple desktop processes were found. No process was closed.' }
        if ($rows.Count -eq 1) {
            $expected = $rows[0]
            Request-ProfileWindowClose $entry $expected
            $rows = @(Get-ProfileDesktopProcesses $entry)
            if ($rows.Count) {
                if ($rows.Count -ne 1 -or -not (Test-SameProfileProcess $expected $rows[0])) { throw 'Profile processes changed. No additional process was closed.' }
                # Refuse to force a visible window, even after an unsuccessful graceful close.
                $process = Get-VerifiedDesktopProcess $rows[0]
                try {
                    $process.Refresh()
                    if ($rows[0].Visible -or $process.MainWindowHandle -ne [IntPtr]::Zero) { throw 'A Codex window is still visible. Close it or finish its work before trying again.' }
                } finally { $process.Dispose() }
                Write-Host 'The window is gone, but the selected desktop process remains in the background.' -ForegroundColor Yellow
                Write-Host 'Forced exit can interrupt unfinished work in THIS profile. No child/worker process is forcibly closed.' -ForegroundColor Yellow
                if ((Read-Host 'Type FORCE to close only this background desktop process, or Enter to cancel') -cne 'FORCE') { return }
                $null = Invoke-ManagerEngine -CommandArgs @('manageable','--profile',$entry.Id)
                Stop-WindowlessProfileProcess $entry $expected
            }
        }
        if (@(Get-ProfileDesktopProcesses $entry).Count -ne 0) { throw 'A desktop process is still present. No additional process was forcibly closed.' }
        # Known descendants may still be shutting down. Never kill workers.
        Start-Sleep -Seconds 2
        $remaining = 0
        foreach ($member in @($snapshot.members)) {
            $candidate = Get-Process -Id ([int]$member.ProcessId) -ErrorAction SilentlyContinue
            if ($null -ne $candidate) {
                try {
                    if (-not $candidate.HasExited -and [Math]::Abs($candidate.StartTime.ToUniversalTime().ToFileTimeUtc() - [long]$member.CreationFileTime) -le 9) { $remaining++ }
                } catch { $remaining++ }
                finally { $candidate.Dispose() }
            }
        }
        if ($remaining -gt 0) {
            Write-Host 'The desktop is closed, but a known descendant may still be active. Wait; no worker was killed.' -ForegroundColor Yellow
            if ($restart) { Write-Host 'Restart deferred. Use the profile number after its work finishes.' -ForegroundColor Yellow }
            return
        }
        Write-Host "'$($entry.Name)' desktop is closed. Independent workers are not inspected or terminated." -ForegroundColor Green
        if ($restart) { Open-ProfileWindow $entry }
    } finally {
        if ($locked) { $mutex.ReleaseMutex() }
        $mutex.Dispose()
    }
}

function Show-CloseProfile([bool]$restart = $false) {
    $action = if ($restart) { 'RESTART' } else { 'CLOSE' }
    $entry = Select-V4Profile "$action PROFILE - Choose a profile"
    if (-not $entry) { return }
    Write-Host "Save your work in '$($entry.Name)' first. Other accounts will not be deliberately closed." -ForegroundColor Yellow
    if ((Read-Host "Type $action to confirm") -cne $action) { return }
    Close-SelectedProfile $entry $restart
}
