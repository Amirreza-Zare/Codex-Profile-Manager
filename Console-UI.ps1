# Presentation only. No account data, process actions, or external dependencies.
function Get-ConsoleWidth {
    try {
        $width = $Host.UI.RawUI.WindowSize.Width
        if ($width -gt 0) { return [int]$width }
    } catch {}
    return 80
}

function Limit-DisplayText([string]$text, [int]$length) {
    $text = $text -replace '[\p{Cc}\p{Cf}]',' '
    if ($length -lt 4) { return '' }
    if ($text.Length -le $length) { return $text }
    return $text.Substring(0,$length-3)+'...'
}

function Format-MemoryMiB($bytes) {
    return ('{0:N0}' -f ([double]$bytes / 1MB))
}
function Get-DisplayedProfileState($row) {
    if (-not $row) { return 'Unknown' }
    switch ($row.state) {
        running { return 'Window open' }
        background { return 'Background' }
        absent { return 'No desktop' }
        default { return 'Unknown' }
    }
}
function Get-StateColor([string]$status) {
    switch ($status) {
        'Window open' { return 'Green' }
        'Background' { return 'Yellow' }
        'No desktop' { return 'Gray' }
        default { return 'Yellow' }
    }
}

function Write-ConsoleTitle([string]$title, [string]$subtitle = '') {
    Write-Host ''
    Write-Host ('  '+$title) -ForegroundColor Cyan
    if ($subtitle) { Write-Host ('  '+$subtitle) -ForegroundColor Gray }
    Write-Host ('  '+('-' * [Math]::Max(8,[Math]::Min(74,(Get-ConsoleWidth)-4)))) -ForegroundColor DarkCyan
}

function Write-ProfileDashboard($entries, $memoryData, [int]$width = (Get-ConsoleWidth)) {
    $rows = @{}
    if ($memoryData) {
        foreach ($item in @($memoryData.profiles)) { $rows[$item.id] = $item }
    }
    $wide = $width -ge 74
    $nameWidth = [Math]::Min(30,[Math]::Max(21,$width-49))
    Write-Host '  PROFILES' -ForegroundColor Cyan
    if ($wide) {
        $format = '  {0,-4} {1,-'+$nameWidth+'} {2,-12} {3,11} {4,11}'
        Write-Host ($format -f 'No.','Profile','Desktop','RAM (MiB)','Commit') -ForegroundColor Gray
    }
    for ($i=0; $i -lt $entries.Count; $i++) {
        $entry=$entries[$i]; $row=$rows[$entry.Id]
        $status=if ($row.cleanup_only) {'helper'} else {Get-DisplayedProfileState $row}
        $color=Get-StateColor $status
        $ram='--'; $private='--'
        if ($row -and $row.measured -gt 0) {
            $marker=if ($row.partial) {'*'} else {''}
            $ram=(Format-MemoryMiB $row.ram)+$marker
            $private=(Format-MemoryMiB $row.private)+$marker
        }
        if ($wide) {
            # Only status is highlighted, so the profile name and memory remain readable.
            $name=Limit-DisplayText ([string]$entry.Name) $nameWidth
            Write-Host (('  {0,-4} {1,-'+$nameWidth+'} ') -f ($i+1),$name) -NoNewline
            Write-Host ('{0,-12}' -f $status) -ForegroundColor $color -NoNewline
            Write-Host (' {0,11} {1,11}' -f $ram,$private)
        } else {
            $name=Limit-DisplayText ([string]$entry.Name) ([Math]::Max(8,$width-8))
            Write-Host ('  [{0}] {1}' -f ($i+1),$name)
            Write-Host ('      '+$status) -ForegroundColor $color
            Write-Host ('      RAM: {0} MiB   Commit: {1} MiB' -f $ram,$private)
        }
    }
    if (-not $entries.Count) { Write-Host '  No profiles registered. Use M to add one.' -ForegroundColor Yellow }
    Write-Host ''
    if ($memoryData -and $memoryData.system) {
        $pressure=[int]$memoryData.system.pressure
        $filled=[Math]::Max(0,[Math]::Min(20,[int][Math]::Floor($pressure/5)))
        $bar=('#' * $filled)+('-' * (20-$filled))
        $color=if ($pressure -ge 85) {'Yellow'} else {'Cyan'}
        Write-Host ('  System RAM: {0}% used' -f $pressure) -ForegroundColor $color -NoNewline
        if ($width -ge 74) { Write-Host ('  ['+$bar+']') -ForegroundColor $color -NoNewline }
        Write-Host ('  ({0} MiB available)' -f (Format-MemoryMiB $memoryData.system.available))
    } else { Write-Host '  System RAM unavailable. Use F to refresh.' -ForegroundColor Yellow }
    if ($memoryData.ram_kind -eq 'private_ws') { Write-Host '  RAM excludes shared pages.' -ForegroundColor Gray }
    elseif ($memoryData) { Write-Host '  RAM includes shared pages.' -ForegroundColor Gray }
    Write-Host '  * Partial estimate   -- Not measured   H for help' -ForegroundColor Gray
    Write-Host ('  Refreshed: '+(Get-Date -Format 'HH:mm:ss')) -ForegroundColor Gray
}

function Write-MainCommands {
    Write-Host ''
    Write-Host '  ACTIONS' -ForegroundColor Cyan
    Write-Host '  [1..n] Open profile   [M] Manage profiles   [S] Shortcuts'
    Write-Host '  [B] Memory Boost     [W] Memory Watch'
    Write-Host '  [C] Close profile    [X] Restart profile'
    Write-Host '  [K] Stop background profile and verified helpers'
    Write-Host ''
    Write-Host '  [F] Refresh          [H] Help              [Q] Quit'
}

function Show-ManagerHelp {
    Write-ConsoleTitle 'HELP'
    Write-Host '  Open: select a profile number and press Enter.'
    Write-Host '  Window open: the desktop has a visible window.' -ForegroundColor Green
    Write-Host '  Background: desktop processes remain; no window was detected.' -ForegroundColor Yellow
    Write-Host '  No desktop: no matching desktop root was found.'
    Write-Host '  Unknown: status could not be verified; try Refresh.'
    Write-Host ''
    Write-Host '  RAM is estimated working set. Private is private memory in MiB.'
    Write-Host '  Estimates cover verified desktop trees, not independent workers.'
    Write-Host '  Memory Boost trims RAM; it cannot repair a memory leak.'
    Write-Host '  Memory Watch shows trends. Auto Boost is off unless you enable it.'
    Write-Host ''
    Write-Host '  Shortcuts: use S to regenerate links and see their location.'
    Write-Host '  Close/Restart: save work first. Forced close requires confirmation.'
    Write-Host '  Stop: ends the verified background group, including its known helpers.'
    Write-Host '  Manage: add, rename or remove a registration, not its stored data.'
}

function Show-ConsolePreview {
    # Fictional profiles only; safe to display without Python, Codex or a registry.
    Write-ConsoleTitle 'CODEX PROFILE MANAGER' 'Interface preview - fictional data'
    $entries=@(
        [pscustomobject]@{Id='demo-main';Name='Existing Codex'},
        [pscustomobject]@{Id='demo-other';Name='Account 2'},
        [pscustomobject]@{Id='demo-test';Name='Test profile'}
    )
    $data=[pscustomobject]@{
        system=[pscustomobject]@{pressure=68;available=(5184*1MB)}
        profiles=@(
            [pscustomobject]@{id='demo-main';state='running';measured=3;partial=$false;working=(780*1MB);private=(540*1MB)},
            [pscustomobject]@{id='demo-other';state='background';measured=2;partial=$false;working=(410*1MB);private=(380*1MB)},
            [pscustomobject]@{id='demo-test';state='absent';measured=0;partial=$false;working=0;private=0}
        )
    }
    Write-ProfileDashboard $entries $data
    Write-MainCommands
    Write-Host ''
    Write-Host '  Preview only. No actions are enabled.' -ForegroundColor Gray
}
