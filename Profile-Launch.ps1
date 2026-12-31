# Windows PowerShell 5.1 launcher. A running process is not necessarily a visible window.
# Only this user's current Windows session and the selected profile are targeted.
function Get-ProfileProcessSnapshot($entry) {
    return (Invoke-ManagerEngine -CommandArgs @('desktop-roots','--profile',$entry.Id))
}
function Get-ProfileDesktopProcesses($entry) {
    $snapshot = Get-ProfileProcessSnapshot $entry
    @($snapshot.processes)
}
function Test-SameProfileProcess($first, $second) {
    return ($null -ne $first -and $null -ne $second -and
        $first.CreationFileTime -and $second.CreationFileTime -and
        [int]$first.ProcessId -eq [int]$second.ProcessId -and
        [string]$first.CreationFileTime -ceq [string]$second.CreationFileTime -and
        $first.SessionId -eq $second.SessionId -and
        $first.ExecutablePath -ieq $second.ExecutablePath)
}
function Get-VerifiedDesktopProcess($row) {
    # The Python descriptor has already been checked for the current user's SID,
    # Windows session, exact managed root, and creation time. No raw arguments returned.
    $process = Get-Process -Id ([int]$row.ProcessId) -ErrorAction Stop
    try {
        $null = $process.Handle
        if ($process.HasExited -or $process.SessionId -ne $row.SessionId -or
            $process.Path -ine $row.ExecutablePath -or
            [Math]::Abs($process.StartTime.ToUniversalTime().ToFileTimeUtc() - [long]$row.CreationFileTime) -gt 9) {
            throw 'The Codex process identity changed. Try again.'
        }
        return $process
    } catch { $process.Dispose(); throw }
}

function Get-ProfileWindowState($entry) {
    $rows = @(Get-ProfileDesktopProcesses $entry)
    if (-not $rows.Count) { return [pscustomobject]@{ State = 'absent'; Processes = @() } }
    $unknown = $false
    $visible = @()
    foreach ($row in $rows) {
        $process = $null
        try {
            $process = Get-VerifiedDesktopProcess $row
            $process.Refresh()
            if ($row.Visible -or $process.MainWindowHandle -ne [IntPtr]::Zero) { $visible += [int]$row.ProcessId }
        } catch { $unknown = $true }
        finally { if ($null -ne $process) { $process.Dispose() } }
    }
    if ($visible.Count) {
        # Never kill a process just because Windows refuses foreground activation.
        try {
            $shell = New-Object -ComObject WScript.Shell
            foreach ($number in $visible) {
                if ($shell.AppActivate([int]$number)) {
                    return [pscustomobject]@{ State = 'focused'; Processes = $rows }
                }
            }
        } catch {}
        return [pscustomobject]@{ State = 'window'; Processes = $rows }
    }
    $state = if ($unknown) { 'unknown' } else { 'background' }
    return [pscustomobject]@{ State = $state; Processes = $rows }
}

function Wait-ProfileWindow($entry) {
    # A normal package activation can take a few seconds. Do not restart a slow app immediately.
    $deadline = [DateTime]::UtcNow.AddSeconds(12)
    do {
        Start-Sleep -Milliseconds 750
        $state = Get-ProfileWindowState $entry
        if ($state.State -in @('focused','window')) { return $state }
    } while ([DateTime]::UtcNow -lt $deadline)
    return $state
}

function Confirm-ProfileRestart($entry) {
    # Visible also when the shortcut opened PowerShell with a hidden window. Default is No.
    $message = "Codex profile '$($entry.Name)' is still running in the background, but no window could be opened.`r`n`r`nRestart ONLY this profile? Any unfinished work in this profile could be interrupted. Other profiles are not closed.`r`n`r`nChoose No if this profile may still be working."
    $shell = New-Object -ComObject WScript.Shell
    return ($shell.Popup($message, 0, 'Codex Profile Manager - Reopen profile', (4 + 48 + 256 + 4096)) -eq 6)
}

function Stop-WindowlessProfileProcess($entry, $expected) {
    $health = Invoke-ManagerEngine -CommandArgs @('profile-status','--profile',$entry.Id)
    if ($health.activity -ne 'idle') {
        throw 'A task may be running. Use Stop on the dashboard for an explicit review.'
    }
    # Revalidate after the user responds. Do not terminate an ambiguous, changed or visible process.
    $rows = @(Get-ProfileDesktopProcesses $entry)
    if ($rows.Count -eq 0) { return }
    if ($rows.Count -ne 1 -or -not (Test-SameProfileProcess $expected $rows[0])) {
        throw 'The background process changed. No process was closed. Open the profile again.'
    }
    $process = Get-VerifiedDesktopProcess $rows[0]
    try {
        $process.Refresh()
        if ($rows[0].Visible -or $process.MainWindowHandle -ne [IntPtr]::Zero) {
            throw 'A Codex window has appeared. No process was closed. Open the profile again.'
        }
        if (-not $process.HasExited) { $process.Kill() }
        if (-not $process.WaitForExit(8000)) { throw 'The selected Codex process did not exit. Retry later.' }
    } finally { $process.Dispose() }
}

function Write-ProfileWindowResult($entry, $state) {
    if ($state.State -eq 'focused') {
        Write-Host "Focused the running '$($entry.Name)' window." -ForegroundColor Green
    } else {
        Write-Host "The '$($entry.Name)' window exists. Use the taskbar or Alt+Tab if Windows prevented focus." -ForegroundColor Yellow
    }
}

function Open-ProfileWindow($entry, $confirmed=$false, $fromNotice=$false) {
    $command = @('launchable','--profile',$entry.Id)
    if ($confirmed) { $command += '--confirm-open' }
    $null = Invoke-ManagerEngine -CommandArgs $command
    $state = Get-ProfileWindowState $entry
    if ($state.State -in @('focused','window')) { Write-ProfileWindowResult $entry $state; return }
    if ($state.State -eq 'unknown') { throw 'The Codex process could not be inspected safely. Try again.' }
    if ($state.State -eq 'absent') {
        if (-not $fromNotice) { Start-ProfileInstance $entry }
        return
    }

    # First try the app's normal activation. Often its single-instance handler opens a new window.
    Write-Host "'$($entry.Name)' is running in the background. Trying to reopen its window..." -ForegroundColor Cyan
    Start-ProfileInstance $entry
    $state = Wait-ProfileWindow $entry
    if ($state.State -in @('focused','window')) { Write-ProfileWindowResult $entry $state; return }
    if ($state.State -ne 'background' -or @($state.Processes).Count -ne 1) {
        throw 'No window was confirmed after reopening. No process was closed. Wait a few seconds and try again.'
    }

    $expected = $state.Processes[0]
    if ($fromNotice) {
        throw 'The profile is still running in the background. Use Reopen in Profile Manager to review it.'
    }
    if (-not (Confirm-ProfileRestart $entry)) {
        Write-Host "Restart canceled for '$($entry.Name)'. No process was closed." -ForegroundColor Yellow
        return
    }
    # Confirmation can outlast the engine's initial startup reservation. Renew it before restarting.
    $null = Invoke-ManagerEngine -CommandArgs @('launchable','--profile',$entry.Id)
    $state = Get-ProfileWindowState $entry
    if ($state.State -in @('focused','window')) { Write-ProfileWindowResult $entry $state; return }
    if ($state.State -eq 'absent') { Start-ProfileInstance $entry; return }
    if ($state.State -ne 'background' -or @($state.Processes).Count -ne 1 -or
        -not (Test-SameProfileProcess $expected $state.Processes[0])) {
        throw 'The profile state changed during confirmation. No process was closed. Try again.'
    }
    Stop-WindowlessProfileProcess $entry $expected
    $state = Get-ProfileWindowState $entry
    if ($state.State -in @('focused','window')) { Write-ProfileWindowResult $entry $state; return }
    if ($state.State -ne 'absent') { throw 'A Codex process is still running. No additional process was closed. Try again.' }
    $null = Invoke-ManagerEngine -CommandArgs @('launchable','--profile',$entry.Id)
    Start-ProfileInstance $entry
    $state = Wait-ProfileWindow $entry
    if ($state.State -in @('focused','window')) { Write-ProfileWindowResult $entry $state; return }
    throw 'The selected profile was restarted, but a window has not appeared yet. No additional processes were closed. Try again shortly.'
}

function Confirm-ProfileOpen($entry, $language) {
    $shell = New-Object -ComObject WScript.Shell
    $message = if ($language -eq 'fa') {
        "پروفایل «$($entry.Name)» متوقف شده است. دوباره باز شود؟"
    } else { "You stopped '$($entry.Name)'. Open this profile again?" }
    return ($shell.Popup($message,0,'Codex Profile Manager - Resume profile',(4+32+256+4096)) -eq 6)
}

function Open-SmartWindow($entry) {
    # This click authorizes exactly the current target. Never offer a forced
    # restart or silently open the Windows profile as an alternative.
    $null = Invoke-ManagerEngine -CommandArgs @('launchable','--profile',$entry.Id,'--smart')
    $state = Get-ProfileWindowState $entry
    if ($state.State -in 'background','absent') {
        Start-ProfileInstance $entry
        $state = Wait-ProfileWindow $entry
    }
    if ($state.State -notin 'focused','window') {
        throw 'No window was confirmed. Nothing was stopped. Check Codex Profile Manager.'
    }
    $null = Invoke-ManagerEngine -CommandArgs @('smart-opened','--profile',$entry.Id)
    Write-ProfileWindowResult $entry $state
}

function Confirm-MemoryWarning($entry, $system, $language) {
    # A launch warning is advisory. Default to No, before clearing any Stop
    # flag or recording a new visit. The user can still choose to proceed.
    $ram = '{0:0.00} GB' -f ($system.available / 1GB)
    $commit = if ($system.commit_limit) { '{0:0.00} GB' -f ($system.commit_free / 1GB) } else { '--' }
    if ($language -eq 'fa') {
        $title = 'کمبود حافظه'
        $message = "رم آزاد $ram | ظرفیت باقی‌مانده تا سقف تعهد ویندوز $commit" +
            [Environment]::NewLine + 'ابتدا کارتان را ذخیره کنید و برنامه‌های اضافی را ببندید.' +
            [Environment]::NewLine + "با این حال «$($entry.Name)» باز شود؟"
    } else {
        $title = 'Low memory'
        $message = "Available RAM $ram | Remaining Windows commit $commit" +
            [Environment]::NewLine + 'Save your work and close unused apps first.' +
            [Environment]::NewLine + "Open '$($entry.Name)' anyway?"
    }
    $shell = New-Object -ComObject WScript.Shell
    return ($shell.Popup($message,0,"Codex Profile Manager - $title",(4+48+256+4096)) -eq 6)
}

function Open-SmartProfile {
    $report = Invoke-ManagerEngine -CommandArgs @('memory-report')
    if (-not $report.smart.id) { throw 'No unambiguous profile. Open Codex Profile Manager to choose one.' }
    $target = @($script:profiles | Where-Object { $_.Id -ceq $report.smart.id })
    if ($target.Count -ne 1) { throw 'Profile selection changed. Please retry.' }
    if ($report.system.warning) {
        $choice = $report.profiles | Where-Object { $_.id -ceq $target[0].Id }
        if ($choice.state -eq 'absent' -and -not (Confirm-MemoryWarning $target[0] $report.system $report.automatic.language)) { return }
    }
    Launch-Profile $target[0] -smart
}

function Launch-Profile($entry, $language='en', [string]$noticeRoot='', [switch]$smart) {
    # Opening always uses fresh process metadata.
    if ($entry.Id -notmatch '^(native|[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12})$') {
        throw 'Invalid profile ID.'
    }
    $mutex = [System.Threading.Mutex]::new($false, ('Local\CodexProfileManager.Launch.' + $entry.Id.ToLowerInvariant()))
    $locked = $false
    try {
        try { $locked = $mutex.WaitOne(0) }
        catch [System.Threading.AbandonedMutexException] { $locked = $true }
        if (-not $locked) { Write-Host 'This profile is already being opened. Please wait.' -ForegroundColor Yellow; return }
        if ($smart) {
            if ($noticeRoot) { throw 'Conflicting launch request.' }
            Open-SmartWindow $entry
            return
        }
        $status = Invoke-ManagerEngine -CommandArgs @('profile-status','--profile',$entry.Id)
        if ($noticeRoot) {
            # A notice can reopen only the same verified background instance.
            if ($status.stopped -or $noticeRoot -cnotmatch '^[0-9a-f]{64}$') { return }
            $report = Invoke-ManagerEngine -CommandArgs @('memory-report')
            $match = @($report.profiles | Where-Object { $_.id -ceq $entry.Id })
            if (-not $report.automatic.enabled -or $match.Count -ne 1 -or $match[0].partial -or
                $match[0].stopped -or $match[0].state -ne 'background' -or $match[0].roots -ne 1 -or
                $match[0].root_identity -cne $noticeRoot) { return }
            Open-ProfileWindow $entry -fromNotice $true
            return
        }
        if ($status.system.warning -and @(Get-ProfileDesktopProcesses $entry).Count -eq 0) {
            # The warning explicitly names the account and asks to open it.
            if (-not (Confirm-MemoryWarning $entry $status.system $language)) { return }
        } elseif ($status.stopped) {
            # A shortcut or another launcher must not silently clear Stop.
            if (-not (Confirm-ProfileOpen $entry $language)) {
                Write-Host 'The profile is still stopped.' -ForegroundColor Yellow
                return
            }
        }
        Open-ProfileWindow $entry ([bool]$status.stopped)
    } finally {
        if ($locked) { $mutex.ReleaseMutex() }
        $mutex.Dispose()
    }
}

function Start-ProfileInstance($entry) {
    if ($entry.Mode -eq 'Native') {
        # Use normal packaged activation for the existing/default app profile.
        Start-Process -FilePath (Join-Path $env:SystemRoot 'explorer.exe') -ArgumentList "shell:AppsFolder\$($script:pkg.PackageFamilyName)!App"
        Write-Host "Requested opening Codex profile: $($entry.Name)" -ForegroundColor Green
        return
    }

    if (-not (Get-Command 'Invoke-CommandInDesktopPackage' -ErrorAction SilentlyContinue)) {
        throw 'Invoke-CommandInDesktopPackage is unavailable. Run this with Windows PowerShell 5.1.'
    }

    $paths = Get-IsolatedPaths $entry
    New-Item -ItemType Directory -Path $paths.Root, $paths.CodexHome, $paths.UserData -Force | Out-Null
    # The narrow launch guard verified an existing file-store config. Never modify it here.

    # UTF-16 VBScript wrapper avoids breaking Unicode Windows usernames/paths.
    # Environment is set INSIDE the packaged child process, not the parent shell.
    $vbsHome = $paths.CodexHome.Replace('"', '""')
    $vbsExe = $script:codexExe.Replace('"', '""')
    $vbsUserData = $paths.UserData.Replace('"', '""')
    $wrapperContent = @"
Set sh = CreateObject("WScript.Shell")
If Len(sh.Environment("PROCESS")("CODEX_SQLITE_HOME")) > 0 Or Len(sh.Environment("PROCESS")("OPENAI_API_KEY")) > 0 Or Len(sh.Environment("PROCESS")("CODEX_API_KEY")) > 0 Then
    MsgBox "Inherited storage or API credential override is set. Launch canceled to preserve isolation.", 48, "Codex Profile Manager"
    WScript.Quit 1
End If
sh.Environment("PROCESS")("CODEX_HOME") = "$vbsHome"
command = Chr(34) & "$vbsExe" & Chr(34) & " --user-data-dir=" & Chr(34) & "$vbsUserData" & Chr(34)
sh.Run command, 1, False
"@
    [System.IO.File]::WriteAllText($paths.Launcher, $wrapperContent, [System.Text.Encoding]::Unicode)

    Invoke-CommandInDesktopPackage `
        -PackageFamilyName $script:pkg.PackageFamilyName `
        -AppId 'App' `
        -Command (Join-Path $env:SystemRoot 'System32\wscript.exe') `
        -Args ('"' + $paths.Launcher + '"') `
        -PreventBreakaway `
        -ErrorAction Stop

    Write-Host "Requested opening '$($entry.Name)'." -ForegroundColor Green
    Write-Host 'Log in inside its window once; the session is stored separately.'
}
