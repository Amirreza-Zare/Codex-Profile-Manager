$script:managerScriptPath = Join-Path $PSScriptRoot 'Codex-Profile-Manager.ps1'
$script:managerDirectory = $PSScriptRoot
$root = Join-Path $env:LOCALAPPDATA 'CodexProfileManager'
$profilesRoot = Join-Path $root 'profiles'
. (Join-Path $PSScriptRoot 'Smart-Shortcuts.ps1')
$script:shortcutFolder = if (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'runtime\python.exe')) {
    Join-Path $root 'Shortcuts'
} else { $script:managerDirectory }
. (Join-Path $PSScriptRoot 'Public-Menu.ps1')
. (Join-Path $PSScriptRoot 'Profile-Launch.ps1')
. (Join-Path $PSScriptRoot 'Memory-Menu.ps1')

function Get-IsolatedPaths($entry) {
    if ($entry.Mode -ne 'Isolated' -or $entry.Id -notmatch '^[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}$') { throw 'Invalid isolated profile ID.' }
    $dir = Join-Path $profilesRoot $entry.Id
    [pscustomobject]@{ Root=$dir; CodexHome=(Join-Path $dir 'codex-home'); UserData=(Join-Path $dir 'user-data'); Launcher=(Join-Path $dir 'launch.vbs') }
}

function Get-ShortcutFilename($entry) {
    if ($entry.Id -notmatch '^(native|[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12})$') { throw 'Invalid shortcut profile ID.' }
    $name = ([string]$entry.Name -replace '[<>:"/\\|?*\x00-\x1F]','_').Trim(' ','.')
    if (-not $name) { $name = 'Profile' }
    if ($name.Length -gt 45) { $name = $name.Substring(0,45) }
    return ('Codex Public - {0} [{1}].lnk' -f $name,$entry.Id)
}
function Get-PublicShortcuts($entry) {
    $id = [regex]::Escape([string]$entry.Id)
    if (-not (Test-Path -LiteralPath $script:shortcutFolder)) { return }
    if ((Get-Item -Force -LiteralPath $script:shortcutFolder).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked shortcut directory.' }
    @((Get-ChildItem -LiteralPath $script:shortcutFolder -File -Filter 'Codex Public - *.lnk' -ErrorAction Stop) | Where-Object { $_.Name -match ('(?i)^Codex Public - .* \['+$id+'\]\.lnk$') })
}
function Sync-ProfileShortcut($entry) {
    $folder = [IO.Directory]::CreateDirectory($script:shortcutFolder)
    if ($folder.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked shortcut directory.' }
    $path = Join-Path $script:shortcutFolder (Get-ShortcutFilename $entry)
    if (Test-Path -LiteralPath $path) {
        $existing = Get-Item -LiteralPath $path -Force
        if ($existing.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Refusing to overwrite a linked shortcut.' }
    }
    $shell = New-Object -ComObject WScript.Shell
    $lnk = $shell.CreateShortcut($path)
    $lnk.TargetPath = Join-Path $PSHOME 'powershell.exe'
    $lnk.Arguments = '-NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "'+$script:managerScriptPath+'" -ProfileId "'+$entry.Id+'"'
    $lnk.WorkingDirectory = $script:managerDirectory
    $lnk.IconLocation = $script:codexExe + ',0'
    $lnk.Description = 'Open local Codex profile: '+$entry.Name
    $lnk.Save()
    foreach ($old in @(Get-PublicShortcuts $entry)) {
        if ($old.FullName -ine $path -and -not ($old.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            Remove-Item -LiteralPath $old.FullName -Force
        }
    }
}
function Sync-AllShortcuts {
    $succeeded=0; $failed=0
    foreach ($entry in $script:profiles) {
        try { Sync-ProfileShortcut $entry; $succeeded++ }
        catch { $failed++; Write-Host "Shortcut warning: $($_.Exception.Message)" -ForegroundColor Yellow }
    }
    return [pscustomobject]@{Succeeded=$succeeded;Failed=$failed}
}
function Show-ShortcutTools {
    Write-ConsoleTitle 'PROFILE SHORTCUTS'
    $result=Sync-AllShortcuts
    Write-Host ("  Generated {0} shortcut(s); {1} failed." -f $result.Succeeded,$result.Failed)
    Write-Host ("  Profile shortcuts: {0}" -f $script:shortcutFolder)
    Write-Host '  Copy a profile shortcut to your desktop for quick access.'
    return ($result.Failed -gt 0)
}
function Refresh-Registrations {
    $script:profiles = @(Invoke-ManagerEngine -CommandArgs @('profiles'))
}
function Add-Profile {
    $name = (Read-Host 'Profile label (do not enter an email or token)').Trim()
    if (-not $name) { return }
    Write-Host 'The new profile uses separate, file-based Codex credential storage.' -ForegroundColor Yellow
    Write-Host 'Its auth file contains access tokens. Keep it private; never commit/share it. Log in normally in Codex.' -ForegroundColor Yellow
    if ((Read-Host 'Type CREATE to acknowledge and create the profile') -cne 'CREATE') { return }
    $entry = Invoke-ManagerEngine -CommandArgs @('add-profile',('--name='+$name),'--file-storage')
    Refresh-Registrations
    Sync-ProfileShortcut $entry
    Write-Host 'Profile registered. Its shortcut is ready.' -ForegroundColor Green
}
function Edit-Profile {
    $entry = Select-V4Profile 'Choose a profile to rename'
    if (-not $entry) { return }
    $name = (Read-Host 'New profile label').Trim()
    if (-not $name) { return }
    $null = Invoke-ManagerEngine -CommandArgs @('rename-profile','--profile',$entry.Id,('--name='+$name))
    Refresh-Registrations
    Sync-ProfileShortcut ($script:profiles | Where-Object {$_.Id -eq $entry.Id} | Select-Object -First 1)
    Write-Host 'Profile renamed and shortcut updated.' -ForegroundColor Green
}
function Remove-Profile {
    $entry = Select-V4Profile 'Choose a registration to remove'
    if (-not $entry) { return }
    Write-Host 'Only the menu registration and this edition''s shortcut will be removed. Profile data will NOT be deleted.' -ForegroundColor Yellow
    if ((Read-Host 'Type REMOVE to confirm') -cne 'REMOVE') { return }
    Remove-Registration $entry
    Refresh-Registrations
    Write-Host 'Registration removed. Its profile data was retained.' -ForegroundColor Green
}
function Remove-Registration($entry) {
    $snapshot = Get-ProfileProcessSnapshot $entry
    if (@($snapshot.processes).Count) { throw 'Close the desktop before removing the registration.' }
    $null = Invoke-ManagerEngine -CommandArgs @('remove-profile','--profile',$entry.Id)
    foreach ($old in @(Get-PublicShortcuts $entry)) { if (-not ($old.Attributes -band [IO.FileAttributes]::ReparsePoint)) { Remove-Item -LiteralPath $old.FullName -Force } }
}
function Show-DirectLaunchError($message) {
    try { $shell=New-Object -ComObject WScript.Shell; [void]$shell.Popup([string]$message,0,'Codex Profile Manager - Launch error',16) }
    catch { Write-Host $message -ForegroundColor Red }
}
function Initialize-Manager {
    if (-not $env:LOCALAPPDATA -or -not $env:USERPROFILE) { throw 'Run this as your normal Windows user.' }
    $principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Run without administrator elevation. This utility does not need it.' }
    $script:pythonExe = Resolve-ManagerPython
    $script:pkg = Get-AppxPackage -Name 'OpenAI.Codex' | Sort-Object Version -Descending | Select-Object -First 1
    if (-not $script:pkg) { throw 'Install the OpenAI.Codex Microsoft Store/MSIX app first.' }
    $script:codexExe = Join-Path $script:pkg.InstallLocation 'app\ChatGPT.exe'
    if (-not (Test-Path -LiteralPath $script:codexExe -PathType Leaf)) { throw 'The installed Codex app layout is unsupported.' }
    $script:profiles = @(Invoke-ManagerEngine -CommandArgs @('init'))
}
