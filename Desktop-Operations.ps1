# Runs on a dedicated STA runspace. Receives data as arguments, never script text.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Manager-Core.ps1')

function Invoke-DesktopOperation($action, $key, $identity, $label, $activity, $language) {
    $message = ''
    $amount = 0
    $problem = ''
    if (-not $script:ready) {
        Initialize-Manager
        $script:ready = $true
        $script:monitorRetryAt = [DateTime]::UtcNow.AddSeconds(15)
    }
    Refresh-Registrations
    if ($key) {
        $matchesById = @($script:profiles | Where-Object { $_.Id -ceq $key })
        if ($matchesById.Count -ne 1) { throw 'Profile registration changed. Refresh first.' }
        $entry = $matchesById[0]
    }
    try {
        switch ($action) {
            'Refresh' {}
            'Open' { Launch-Profile $entry $language }
            'Stop' {
                $result = Stop-BackgroundProfile $entry $identity $activity
                $amount = $result.exited
                $message = 'Stopped'
            }
            { $_ -in 'EnableAuto','DisableAuto' } {
                $mode = if ($action -eq 'EnableAuto') { 'on' } else { 'off' }
                $null = Invoke-ManagerEngine -CommandArgs @('auto-stop','--mode',$mode,'--language',$language)
                $script:monitorRetryAt = [DateTime]::UtcNow.AddSeconds(15)
                $message = if ($mode -eq 'on') { 'AutoEnabled' } else { 'AutoDisabled' }
            }
            'Close' {
                $null = Invoke-ManagerEngine -CommandArgs @('manageable','--profile',$entry.Id)
                $rows = @(Get-ProfileDesktopProcesses $entry)
                if ($rows.Count -ne 1 -or -not $rows[0].Visible) { throw 'Window state changed. Refresh and retry.' }
                Request-ProfileWindowClose $entry $rows[0]
                $message = 'CloseRequested'
            }
            'Trim' {
                $result = Invoke-ManagerEngine -CommandArgs @('memory-boost','--profile',$entry.Id)
                $amount = $result.trimmed
                $message = 'Trimmed'
            }
            'Shortcuts' {
                $result = Sync-AllShortcuts
                if ($result.Failed) { throw 'Some shortcuts could not be generated. Check write access to this folder.' }
                if ($result.Succeeded) {
                    Start-Process -FilePath (Join-Path $env:SystemRoot 'explorer.exe') -ArgumentList ('"'+$script:shortcutFolder+'"')
                }
                $message = 'LinksCreated'
                $amount = $result.Succeeded
            }
            'SmartLinks' {
                $link = Sync-SmartShortcuts
                Start-Process -FilePath (Join-Path $env:SystemRoot 'explorer.exe') -ArgumentList ('/select,"'+$link+'"')
                $message = 'SmartReady'
            }
            'Remove' { Remove-Registration $entry; $message = 'Removed' }
            'Add' {
                $entry = Invoke-ManagerEngine -CommandArgs @('add-profile',('--name='+$label),'--file-storage')
                $message = 'Added'
            }
            'Rename' {
                $null = Invoke-ManagerEngine -CommandArgs @('rename-profile','--profile',$entry.Id,('--name='+$label))
                $entry.Name = $label
                $message = 'Renamed'
            }
            default { throw 'Unknown action.' }
        }
        if ($action -in 'Add','Rename') {
            try { Sync-ProfileShortcut $entry }
            catch { throw 'Profile saved. Shortcut creation failed. Check folder permissions and try Shortcuts.' }
        }
    } catch { $problem = $_.Exception.Message }
    Refresh-Registrations
    $data = $null
    try {
        $data = Invoke-ManagerEngine -CommandArgs @('memory-report')
        if ($data.automatic.enabled -and -not $data.automatic.running) {
            if ($message -eq 'AutoEnabled') { $message = 'Starting' }
            if ($action -eq 'Refresh' -and [DateTime]::UtcNow -ge $script:monitorRetryAt) {
                # init rechecks the saved preference and the single-instance
                # watcher without rewriting the setting or cancelling a timer.
                $script:monitorRetryAt = [DateTime]::UtcNow.AddSeconds(45)
                $null = Invoke-ManagerEngine -CommandArgs @('init')
            }
        }
    }
    catch { if (-not $problem) { $problem = $_.Exception.Message } }
    [pscustomobject]@{
        Entries = $script:profiles; Data = $data; Message = $message
        Amount = $amount; Problem = $problem
    }
}
