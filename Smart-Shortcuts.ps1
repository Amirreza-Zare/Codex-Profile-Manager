# Windows PowerShell 5.1. Only shortcuts owned by this manager may be updated.
param([switch]$Install)
$ErrorActionPreference='Stop'

function Get-ManagerInstallFolder {
    Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\CodexProfileManager'
}

function Set-ManagerLink($path, $target, $arguments, $icon, $description) {
    $shell = New-Object -ComObject WScript.Shell
    if (Test-Path -LiteralPath $path) {
        $item = Get-Item -Force -LiteralPath $path
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint -or
            $shell.CreateShortcut($path).Description -cne $description) {
            throw ('An unrelated shortcut already exists: ' + $path)
        }
    }
    $link = $shell.CreateShortcut($path)
    $link.TargetPath = $target
    $link.WorkingDirectory = Split-Path -LiteralPath $target
    $link.Arguments = $arguments
    $link.Description = $description
    $link.IconLocation = $icon + ',0'
    $link.Save()
}

function Sync-SmartShortcuts([switch]$IncludeManager) {
    $homeDir = Get-ManagerInstallFolder
    $manager = Join-Path $homeDir 'Codex Profile Manager.exe'
    $smart = Join-Path $homeDir 'ChatGPT Smart.exe'
    $argsText = ''
    if (-not (Test-Path -LiteralPath $smart -PathType Leaf)) {
        if ($IncludeManager) { throw 'Application files are missing.' }
        $smart = Join-Path $PSHOME 'powershell.exe'
        $main = Join-Path $PSScriptRoot 'Codex-Profile-Manager.ps1'
        $argsText = '-NoLogo -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File "' + $main + '" -Smart'
    }
    $pkgInfo = Get-AppxPackage -Name 'OpenAI.Codex' | Sort-Object Version -Descending | Select-Object -First 1
    $icon = $smart
    if ($pkgInfo) {
        $exe = Join-Path $pkgInfo.InstallLocation 'app\ChatGPT.exe'
        if (Test-Path -LiteralPath $exe -PathType Leaf) { $icon = $exe }
    }
    $desktop = [Environment]::GetFolderPath('DesktopDirectory')
    $programs = Join-Path ([Environment]::GetFolderPath('Programs')) 'Codex Profile Manager'
    if ((Test-Path -LiteralPath $programs) -and ((Get-Item -Force -LiteralPath $programs).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Linked Start menu folder is not supported.'
    }
    $null = [IO.Directory]::CreateDirectory($programs)
    foreach ($folder in @($programs,$desktop)) {
        $path = Join-Path $folder 'ChatGPT Smart.lnk'
        Set-ManagerLink $path $smart $argsText $icon 'Codex Profile Manager - Open the most recent profile'
        if ($IncludeManager) {
            Set-ManagerLink (Join-Path $folder 'Codex Profile Manager.lnk') $manager '' $manager 'Codex Profile Manager - Manage profiles'
        }
    }
    return (Join-Path $programs 'ChatGPT Smart.lnk')
}

if ($Install) {
    $null = Sync-SmartShortcuts -IncludeManager
}
