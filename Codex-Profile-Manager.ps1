# Independent local Codex Desktop utility. Always run as the normal Windows user.
param([string]$ProfileId = '',[switch]$Version,[switch]$Preview,[string]$NoticeRoot = '',[switch]$Smart)
$ErrorActionPreference = 'Stop'
if ($Version) { Write-Output 'Codex Profile Manager | ChatGPT Smart'; return }
. (Join-Path $PSScriptRoot 'Console-UI.ps1')
if ($Preview) { Show-ConsolePreview; return }
. (Join-Path $PSScriptRoot 'Manager-Core.ps1')
try {
    if ($NoticeRoot -and (-not $ProfileId -or $NoticeRoot -cnotmatch '^[0-9a-f]{64}$')) { return }
    Initialize-Manager
    if ($Smart) {
        if ($ProfileId -or $NoticeRoot) { throw 'Conflicting launch request.' }
        Open-SmartProfile
        return
    }
    if ($ProfileId) {
        $entry = @($script:profiles | Where-Object { $_.Id -ceq $ProfileId })
        if ($entry.Count -ne 1) { throw 'Profile no longer registered. Refresh shortcuts.' }
        Launch-Profile $entry[0] -noticeRoot $NoticeRoot
        return
    }
} catch {
    if ($ProfileId -or $Smart) { Show-DirectLaunchError "Cannot open profile: $($_.Exception.Message)" }
    else { Write-Host "Startup error: $($_.Exception.Message)" -ForegroundColor Red; [void](Read-Host 'Press Enter to exit') }
    return
}
$shortcutResult=Sync-AllShortcuts
$shortcutWarning=($shortcutResult.Failed -gt 0)
:MenuLoop while ($true) {
    if (-not [Console]::IsOutputRedirected) { Clear-Host }
    Write-ConsoleTitle 'CODEX PROFILE MANAGER' 'Local Windows utility | Independent and unofficial'
    if (-not [Console]::IsOutputRedirected) { Write-Progress -Activity 'Refreshing local profiles and memory' -Status 'Reading local status' }
    $registryReady=$true
    try { Refresh-Registrations } catch {
        $registryReady=$false
        Write-Host '  Registry refresh failed. Profile actions are disabled until refresh succeeds.' -ForegroundColor Yellow
    }
    $memoryData=if ($registryReady) { Get-MemoryDashboard } else { $null }
    if (-not [Console]::IsOutputRedirected) { Write-Progress -Activity 'Refreshing local profiles and memory' -Completed }
    if ($shortcutWarning) { Write-Host '  Some shortcuts could not be generated. Use S to retry.' -ForegroundColor Yellow }
    Write-Host ''
    if ($registryReady) {
        Write-ProfileDashboard $script:profiles $memoryData
        Write-MainCommands
    } else {
        Write-Host '  [F] Retry refresh   [H] Help   [Q] Quit'
    }
    $choice=([string](Read-Host '  Select action')).Trim()
    if (-not $registryReady -and $choice -notmatch '^(?i:[fhq]?)$') { continue MenuLoop }
    try {
        switch -Regex ($choice) {
            '^(?i:q)$' { return }
            '^(?i:f)$' { continue MenuLoop }
            '^(?i:b)$' { Show-MemoryBoost; break }
            '^(?i:k)$' { Show-BackgroundStop $memoryData; break }
            '^(?i:w)$' { Show-MemoryWatch; break }
            '^(?i:h)$' { Show-ManagerHelp; break }
            '^(?i:s)$' { $shortcutWarning=Show-ShortcutTools; break }
            '^(?i:c)$' { Show-CloseProfile; break }
            '^(?i:x)$' { Show-CloseProfile $true; break }
            '^(?i:m)$' {
                Write-ConsoleTitle 'MANAGE PROFILES'
                Write-Host '  [A] Add profile   [E] Rename profile'
                Write-Host '  [D] Remove registration only   [Enter] Back'
                switch (([string](Read-Host '  Select action')).Trim()) {
                    a { Add-Profile }; e { Edit-Profile }; d { Remove-Profile }
                    '' { continue MenuLoop }
                    default { Write-Host 'Choose a displayed command.' -ForegroundColor Yellow }
                }; break
            }
            '^\d+$' {
                $n=0
                if ([int]::TryParse($choice,[ref]$n) -and $n -ge 1 -and $n -le $script:profiles.Count) { Launch-Profile $script:profiles[$n-1] }
                else { Write-Host 'Invalid profile number.' -ForegroundColor Yellow }; break
            }
            '^$' { if ([Console]::IsInputRedirected) {return}; continue MenuLoop }
            default { Write-Host 'Choose a displayed command.' -ForegroundColor Yellow }
        }
    } catch { Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red }
    [void](Read-Host 'Press Enter to return to the dashboard')
}
