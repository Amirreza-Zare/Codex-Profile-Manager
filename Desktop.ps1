# Windows PowerShell 5.1, WPF. No server, WebView, external fonts or network calls.
param([switch]$Preview, [switch]$NoShow, [ValidateSet('en','fa')][string]$Locale = 'en')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
. (Join-Path $PSScriptRoot 'Desktop-Strings.ps1')

function Read-Layout($name) {
    [IO.File]::ReadAllText((Join-Path $PSScriptRoot $name))
}

function Add-Ribbon {
    # Two families of Bezier curves intersect along the right edge of the RAM panel.
    $canvas = $ui.Ribbon
    $canvas.Clip = [Windows.Media.RectangleGeometry]::new([Windows.Rect]::new(0,0,420,146),16,16)
    $light = [Windows.Media.RadialGradientBrush]::new([Windows.Media.Color]'#777344FD',[Windows.Media.Color]'#00231A48')
    $light.Center = [Windows.Point]::new(.75,.56)
    $light.RadiusX = .48
    $light.RadiusY = .8
    $canvas.Background = $light
    foreach ($layer in 0,1) {
        for ($i=0; $i -lt 34; $i++) {
            $p = [Windows.Shapes.Path]::new()
            $start = 80 + $i*2
            if ($layer -eq 0) {
                $d = 'M0,{0} C110,{1} 166,{2} 244,{3} S348,{4} 426,{5}' -f $start,(220-$i),(20+$i*3),(67+$i*2),(148-$i*5),(45-$i)
                $p.Stroke = '#9571FF'
                $p.Opacity = .19 + $i*.009
            } else {
                $d = 'M2,{0} C128,{1} 157,{2} 243,{3} S356,{4} 425,{5}' -f (82+$i*2),(24+$i*4),(175-$i*2),(94-$i),(1+$i),(62+$i*3)
                $p.Stroke = if ($i -lt 14) { '#8B6DFF' } else { '#B99CFF' }
                $p.Opacity = .26 + $i*.011
            }
            $p.Data = [Windows.Media.Geometry]::Parse($d)
            $p.StrokeThickness = .85
            [void]$canvas.Children.Add($p)
        }
    }
}

function Set-Gauge($percent) {
    $ui.Gauge.Data = $null
    if ($null -eq $percent) { $ui.Pressure.Text = '--'; return }
    $ui.Pressure.Text = "$percent%"
    if ($percent -le 0) { return }
    if ($percent -ge 100) {
        $ui.Gauge.Data = [Windows.Media.EllipseGeometry]::new([Windows.Point]::new(47,47),43,43)
        return
    }
    $angle = $percent * [Math]::PI / 50
    $arc = [Windows.Media.ArcSegment]::new()
    $arc.Point = [Windows.Point]::new((47 + 43*[Math]::Sin($angle)),(47 - 43*[Math]::Cos($angle)))
    $arc.Size = [Windows.Size]::new(43,43)
    $arc.IsLargeArc = $percent -gt 50
    $arc.SweepDirection = 'Clockwise'
    $curve = [Windows.Media.PathFigure]::new()
    $curve.StartPoint = [Windows.Point]::new(47,4)
    $curve.Segments.Add($arc)
    $geometry = [Windows.Media.PathGeometry]::new()
    $geometry.Figures.Add($curve)
    $ui.Gauge.Data = $geometry
}

function Format-Size($bytes) {
    if ($null -eq $bytes) { return '--' }
    if ($bytes -gt 0 -and $bytes -lt 1MB) { return '<1 MB' }
    if ($bytes -ge 1GB) { return ('{0:0.00} GB' -f ($bytes/1GB)) }
    return ('{0:N0} MB' -f ($bytes/1MB))
}

function Get-Sample {
    $entries = @(
        [pscustomobject]@{Id='native'; Name='Existing Codex'; Mode='Native'}
        [pscustomobject]@{Id='sample-2'; Name='Account2'; Mode='Isolated'}
        [pscustomobject]@{Id='sample-3'; Name='Account3'; Mode='Isolated'}
    )
    $data = [pscustomobject]@{
        smart = [pscustomobject]@{id='sample-3'; reason='window'}
        ram_kind = 'private_ws'
        system = [pscustomobject]@{pressure=68; available=(5184*1MB); total=16GB}
        profiles = @(
            [pscustomobject]@{id='native'; state='absent'; count=0; measured=0; ram=0; working=0; private=0; roots=0}
            [pscustomobject]@{id='sample-2'; state='background'; count=12; measured=12; ram=684MB; working=1203MB; private=969MB; roots=1; identity='demo'}
            [pscustomobject]@{id='sample-3'; state='running'; count=14; measured=14; ram=847MB; working=1522MB; private=1340MB; roots=1; identity='demo'}
        )
    }
    [pscustomobject]@{Entries=$entries; Data=$data}
}

function Initialize-WindowBounds {
    # Borderless WPF normally maximizes over the taskbar. Set native pixel
    # bounds relative to the selected monitor, including top/left taskbars.
    if (-not ('CodexProfileManager.WorkArea' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace CodexProfileManager {
    public static class WorkArea {
        [StructLayout(LayoutKind.Sequential)] struct Rect { public int Left, Top, Right, Bottom; }
        [StructLayout(LayoutKind.Sequential)] struct MonitorInfo {
            public int Size;
            public Rect Monitor, Work;
            public int Flags;
        }
        [StructLayout(LayoutKind.Sequential)] struct Point { public int X, Y; }
        [StructLayout(LayoutKind.Sequential)] struct MinMax {
            public Point Reserved, MaxSize, MaxPosition, MinTrack, MaxTrack;
        }
        [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr window, int flags);
        [DllImport("user32.dll")] static extern bool GetMonitorInfoW(IntPtr monitor, ref MonitorInfo info);
        public static IntPtr Hook(IntPtr hwnd, int msg, IntPtr wParam, IntPtr lParam, ref bool handled) {
            if (msg != 0x24 || lParam == IntPtr.Zero) return IntPtr.Zero; // WM_GETMINMAXINFO
            var info = new MonitorInfo();
            info.Size = Marshal.SizeOf(typeof(MonitorInfo));
            if (!GetMonitorInfoW(MonitorFromWindow(hwnd, 2), ref info)) return IntPtr.Zero;
            var area = info.Work;
            if (area.Right <= area.Left || area.Bottom <= area.Top) return IntPtr.Zero;
            var bounds = (MinMax)Marshal.PtrToStructure(lParam, typeof(MinMax));
            bounds.MaxPosition.X = area.Left - info.Monitor.Left;
            bounds.MaxPosition.Y = area.Top - info.Monitor.Top;
            bounds.MaxSize.X = area.Right - area.Left;
            bounds.MaxSize.Y = area.Bottom - area.Top;
            Marshal.StructureToPtr(bounds, lParam, false);
            handled = true;
            return IntPtr.Zero;
        }
    }
}
'@
    }
    $window.Add_SourceInitialized({
        $source = [Windows.Interop.HwndSource]::FromHwnd(([Windows.Interop.WindowInteropHelper]::new($window)).Handle)
        $source.AddHook([Delegate]::CreateDelegate([Windows.Interop.HwndSourceHook], [CodexProfileManager.WorkArea].GetMethod('Hook')))
    })
}

function Update-CaptionButtons {
    $maximized = $window.WindowState -eq 'Maximized'
    $ui.MaximizeIcon.Visibility = if ($maximized) { 'Collapsed' } else { 'Visible' }
    $ui.RestoreIcon.Visibility = if ($maximized) { 'Visible' } else { 'Collapsed' }
    $ui.Maximize.ToolTip = if ($maximized) { $words.RestoreWindow } else { $words.MaximizeWindow }
    $ui.Minimize.ToolTip = $words.MinimizeWindow
    $ui.Quit.ToolTip = $words.QuitWindow
    foreach ($button in $ui.Minimize, $ui.Maximize, $ui.Quit) {
        [Windows.Automation.AutomationProperties]::SetName($button, $button.ToolTip)
    }
}

function Set-Language {
    $script:words = if ($Locale -eq 'fa') { $Persian } else { $English }
    Update-CaptionButtons
    $ui.Screen.FlowDirection = if ($Locale -eq 'fa') { 'RightToLeft' } else { 'LeftToRight' }
    $ui.PreviewText.Text = $words.Preview
    $ui.LanguageText.Text = $words.Language
    $ui.Help.ToolTip = $words.Help
    $ui.Refresh.ToolTip = $words.Refresh
    foreach ($name in 'SystemLabel','CodexLabel','BackgroundLabel','ProfileLabel') { $ui[$name].Text = $words[$name] }
    $ui.AddLabel.Text = $words.Add
    $ui.ShortcutLabel.Text = $words.Shortcuts
    $ui.ToolsLabel.Text = $words.Tools
    foreach ($name in 'All','Running','Background') { $ui[$name].Content = $words[$name] }
    [Windows.Automation.AutomationProperties]::SetName($ui.LabelField,$words.Label)
}

function New-ProfileRow($entry,$stat,$index) {
    $row = [Windows.Markup.XamlReader]::Parse($rowSource)
    $state = if ($stat) { $stat.state } else { 'unknown' }
    $helperOnly = $state -eq 'absent' -and $stat.detached -gt 0
    $target = [pscustomobject]@{Entry=$entry; Stat=$stat}
    $name = $row.FindName('ProfileName')
    $name.Text = $entry.Name
    $name.ToolTip = $entry.Name
    if ($entry.Id -ceq $model.Data.smart.id) {
        $badge = $row.FindName('SmartBadge')
        $badge.Visibility = 'Visible'
        $badge.ToolTip = $words.SmartHint
        [Windows.Automation.AutomationProperties]::SetName($badge,$words.SmartHint)
    }
    $row.FindName('Kind').Text = $words[$entry.Mode]
    $detail = $row.FindName('Kind')
    if ($state -eq 'absent' -and $stat.stopped) {
        $detail.Text = $words.Held
        $detail.Foreground = '#C7AEFF'
    }
    if ($helperOnly) {
        $detail.Text = $words.CrashHelper
        $detail.Foreground = '#FBC16B'
    }
    if ($state -eq 'background') {
        if ($stat.activity -in 'busy','unknown') {
            $detail.Text = if ($stat.activity -eq 'busy') { $words.Busy } else { $words.Unverified }
            $detail.Foreground = '#FBC16B'
        } elseif ($null -ne $stat.timer) {
            $detail.Text = $words.Countdown -f $stat.timer
            $detail.Foreground = '#C7AEFF'
        }
    }
    $palette = @(
        @('#433271','#322451','#D6C7FF'),
        @('#613959','#3D2449','#FFBBDB'),
        @('#264D66','#1D344C','#9EDFFF'),
        @('#2C594F','#183938','#87F2D1'),
        @('#634634','#422C29','#FFD1A5')
    )
    $tileIndex = 0
    if ($entry.Mode -ne 'Native') {
        $tileIndex = 1 + (($index + 3) % 4)
        $row.FindName('NativeIcon').Visibility = 'Collapsed'
        $clean = $entry.Name.Trim()
        $letters = [Globalization.StringInfo]::GetNextTextElement($clean)
        if ($clean -match '([0-9])$' -and $clean.Length -gt 1) { $letters += $Matches[1] }
        elseif ($clean -match '\s+(\p{L})\S*$') { $letters += $Matches[1] }
        $row.FindName('Avatar').Text = $letters.ToUpperInvariant()
        $row.FindName('Avatar').Foreground = $palette[$tileIndex][2]
    }
    $row.FindName('Tile').Background = [Windows.Media.LinearGradientBrush]::new(
        [Windows.Media.Color]$palette[$tileIndex][0],[Windows.Media.Color]$palette[$tileIndex][1],55.0)
    $color = switch ($state) {
        'running' { '#61DFB1'; '#17342F' }
        'background' { '#FBC16B'; '#392D21' }
        default { '#B2B4CA'; '#272935' }
    }
    if ($helperOnly) { $color = @('#FBC16B','#392D21') }
    $row.FindName('Status').Text = if ($helperOnly) { $words.HelperOnly } else { $words[$state] }
    $row.FindName('Status').Foreground = $color[0]
    $row.FindName('Dot').Fill = $color[0]
    $row.FindName('Badge').Background = $color[1]
    $memory = $row.FindName('Memory')
    $memory.Text = if ($stat.measured) { (Format-Size $stat.ram) + $(if ($stat.partial) {'*'}) }
                   elseif ($state -eq 'absent' -and -not $stat.count) { '0 MB' } else { '--' }
    if ($stat.measured) {
        $memory.ToolTip = $ui.BackgroundValue.ToolTip + [Environment]::NewLine + ($words.RamDetails -f (Format-Size $stat.working),(Format-Size $stat.private))
        if ($stat.detached) { $memory.ToolTip += [Environment]::NewLine + ($words.DetachedCount -f $stat.detached) }
    }
    $row.FindName('Processes').Text = if (-not $stat -or ($state -eq 'unknown' -and -not $stat.count)) { $words.Unknown }
        elseif ($stat.count -eq 1) { $words.SingleProcess } else { $words.Processes -f $stat.count }
    $open = $row.FindName('Open')
    $stop = $row.FindName('Stop')
    $more = $row.FindName('More')
    $open.Tag = $stop.Tag = $more.Tag = $target
    $row.FindName('OpenText').Text = switch ($state) {
        'background' { $words.Reopen }; 'running' { $words.Focus }; default { $words.Open }
    }
    $row.FindName('StopText').Text = if ($helperOnly) { $words.Clean } else { $words.Stop }
    if ($state -ne 'background' -and -not $helperOnly) { $stop.Visibility = 'Collapsed' }
    $stop.IsEnabled = (($state -eq 'background' -and $stat.roots -eq 1) -or ($helperOnly -and $stat.cleanup_only)) -and -not $stat.partial -and [bool]$stat.identity
    $more.ToolTip = $words.More
    [Windows.Automation.AutomationProperties]::SetName($more,($words.More + ' ' + $entry.Name))
    $open.Add_Click({param($source,$eventArgs) Start-Action 'Open' $source.Tag})
    $stop.Add_Click({param($source,$eventArgs) Show-Dialog 'Stop' $source.Tag})
    $more.Add_Click({param($source,$eventArgs) Show-Dialog 'More' $source.Tag})
    return $row
}

function Show-Dashboard {
    $data = $model.Data
    $auto = [bool]$data.automatic.enabled
    $ui.AutoLabel.Text = if (-not $auto) { $words.AutoOff } elseif ($data.automatic.running) { $words.AutoOn } else { $words.AutoPending }
    $ui.AutoDot.Fill = if (-not $auto) { '#A6A7B9' } elseif ($data.automatic.running) { '#61DFB1' } else { '#FBC16B' }
    $ui.Auto.ToolTip = if ($auto -and -not $data.automatic.running) { $words.Starting } elseif ($auto) { $words.DisableAutoBody } else { $words.EnableAutoBody }
    $ui.Total.Text = [string]$model.Entries.Count
    Set-Gauge $data.system.pressure
    $ui.Usage.Text = '--'
    $ui.Available.Text = $ui.CodexDetail.Text = $ui.BackgroundDetail.Text = ''
    $ui.CodexValue.Text = $ui.BackgroundValue.Text = '--'
    $ui.MemoryWarning.Visibility = 'Collapsed'
    $ui.MemoryWarningText.Text = ''
    $ui.MemorySummary.Height = 148
    $ui.MemorySummary.Margin = '30,24,30,0'
    $ui.Usage.ToolTip = $ui.Available.ToolTip = $null
    if ($data.system) {
        $ui.Usage.Text = '{0:0.0} / {1:0.0} GB' -f (($data.system.total-$data.system.available)/1GB),($data.system.total/1GB)
        $free = Format-Size $data.system.available
        if ($Locale -eq 'fa') { $free = [char]0x200e + $free }
        $ui.Available.Text = $words.Available -f $free
        if ($data.system.commit_limit) {
            $ui.Usage.ToolTip = $ui.Available.ToolTip = $words.CommitUsage -f (Format-Size $data.system.commit_used),(Format-Size $data.system.commit_limit)
        }
        if ($data.system.warning) {
            $remaining = Format-Size $data.system.commit_free
            if ($Locale -eq 'fa') { $remaining = [char]0x200e + $remaining }
            $ui.MemoryWarningText.Text = $words.MemoryWarning -f $free,$remaining
            $ui.MemorySummary.Height = 116
            $ui.MemorySummary.Margin = '30,12,30,0'
            $ui.MemoryWarning.Visibility = 'Visible'
        }
        $active = @($data.profiles | Where-Object { $_.roots -gt 0 -or $_.detached })
        $background = @($active | Where-Object { $_.state -eq 'background' -or ($_.state -eq 'absent' -and $_.detached) })
        $ui.CodexValue.ToolTip = $ui.BackgroundValue.ToolTip = if ($data.ram_kind -eq 'private_ws') { $words.PrivateRam } else { $words.SharedRam }
        $ui.CodexLabel.Text = if ($data.ram_kind -eq 'private_ws') { $words.CodexLabel } else { $words.SharedLabel }
        $partial = if (@($data.profiles | Where-Object { $_.partial -or $_.state -eq 'unknown' }).Count) { '*' } else { '' }
        $ui.CodexValue.Text = (Format-Size ([long]($active | Measure-Object ram -Sum).Sum)) + $partial
        $ui.BackgroundValue.Text = (Format-Size ([long]($background | Measure-Object ram -Sum).Sum)) + $partial
        $ui.CodexDetail.ToolTip = $null
        if ($data.unassigned) {
            $ui.CodexDetail.ToolTip = $words.Unassigned -f $data.unassigned
            $ui.CodexValue.ToolTip += [Environment]::NewLine + $ui.CodexDetail.ToolTip
        }
        $desktops = @($active | Where-Object { $_.roots -gt 0 }).Count
        $ui.CodexDetail.Text = if ($desktops -eq 1) { $words.ActiveOne } else { $words.ActiveCount -f $desktops }
        $ui.BackgroundDetail.Text = if ($background.Count -eq 1) { $words.BackgroundOne } else { $words.BackgroundCount -f $background.Count }
        if ($background.Count -and -not @($background | Where-Object { $_.roots -gt 0 }).Count) {
            $ui.BackgroundDetail.Text = $words.HelperOnly
        }
        if ($partial) { $ui.CodexDetail.Text = $words.Partial }
    }
    foreach ($name in 'All','Running','Background') {
        $selected = $filter -eq $name
        $ui[$name].Background = if ($selected) { '#343147' } else { 'Transparent' }
        $ui[$name].Foreground = if ($selected) { '#F4EEFF' } else { '#ABACC1' }
    }
    $ui.Rows.Children.Clear()
    $index = 0
    foreach ($entry in $model.Entries) {
        $stat = $data.profiles | Where-Object { $_.id -ceq $entry.Id } | Select-Object -First 1
        if ($filter -eq 'All' -or $filter -eq $stat.state -or ($filter -eq 'Background' -and $stat.state -eq 'absent' -and $stat.detached)) {
            [void]$ui.Rows.Children.Add((New-ProfileRow $entry $stat $index))
        }
        $index++
    }
    $ui.Empty.Text = if ($ui.Rows.Children.Count) { '' } elseif (-not $model) { $words.Loading }
        elseif (-not $model.Entries.Count) { $words.First } else { $words.Empty }
    $ui.Updated.Text = if ($lastUpdate) { $words.Updated -f $lastUpdate } else { $words.Loading }
}

function Show-Notice($text, $errorNotice=$false) {
    $ui.NoticeText.Text = $text
    $ui.Notice.Background = if ($errorNotice) { '#3A212F' } else { '#28233C' }
    $ui.Notice.Visibility = if ($text) { 'Visible' } else { 'Collapsed' }
}

function Hide-Dialog {
    $ui.Overlay.Visibility = 'Collapsed'
    $ui.Dashboard.IsEnabled = $true
    $ui.Language.IsEnabled = $ui.Help.IsEnabled = $true
    $script:pendingDialog = $null
}

function Show-Dialog($action, $target=$null) {
    $script:pendingDialog = [pscustomobject]@{Action=$action; Target=$target}
    $entry = $target.Entry
    $ui.Dashboard.IsEnabled = $false
    $ui.Language.IsEnabled = $ui.Help.IsEnabled = $false
    $ui.Overlay.Visibility = 'Visible'
    $ui.DialogTitle.Text = $words[$action]
    $ui.DialogBody.Text = $words[$action+'Body']
    $ui.Options.Children.Clear()
    $ui.Field.Visibility = 'Collapsed'
    $ui.LabelField.Text = ''
    $ui.Confirm.Visibility = 'Visible'
    $ui.Confirm.Content = $words[$action]
    $ui.Confirm.Background = $window.FindResource('Purple')
    $ui.Confirm.BorderBrush = '#A28BFF'
    $ui.Cancel.Content = $words.Cancel
    if ($action -in 'Remove','Stop') {
        $ui.Confirm.Background = '#C5415A'
        $ui.Confirm.BorderBrush = '#EC6980'
    }
    switch ($action) {
        'Shortcuts' {
            $current = @($model.Entries | Where-Object { $_.Id -ceq $model.Data.smart.id })
            $label = if ($current.Count -eq 1) { $current[0].Name } else { $words.Unknown }
            $ui.DialogTitle.Text = 'ChatGPT Smart'
            $ui.DialogBody.Text = $words.ShortcutsBody -f $label
            $ui.Confirm.Content = $words.SmartLinks
            $script:pendingDialog.Action = 'SmartLinks'
            $button = [Windows.Controls.Button]::new()
            $button.Content = $words.Individual
            $button.Margin = '0,10,0,0'
            $button.Add_Click({ Hide-Dialog; Start-Action 'Shortcuts' })
            [void]$ui.Options.Children.Add($button)
        }
        'Help' {
            $ui.Cancel.Content = $words.Done
            $ui.Confirm.Visibility = 'Collapsed'
        }
        'More' {
            $ui.DialogTitle.Text = $entry.Name
            $ui.DialogBody.Text = $words[$entry.Mode]
            $ui.Confirm.Visibility = 'Collapsed'
            $items = @('Rename')
            if ($target.Stat.state -eq 'running') { $items += 'Close' }
            if ($target.Stat.state -in 'running','background') { $items += 'Trim' }
            if ($target.Stat.state -eq 'absent' -and -not $target.Stat.count) { $items += 'Remove' }
            foreach ($item in $items) {
                $button = [Windows.Controls.Button]::new()
                $button.Content = $words[$item]
                $button.Tag = $item
                $button.Margin = '0,9,0,0'
                $button.Add_Click({param($source,$eventArgs) Show-Dialog $source.Tag $pendingDialog.Target})
                [void]$ui.Options.Children.Add($button)
            }
        }
        'Stop' {
            $ui.DialogTitle.Text = $words.StopTitle -f $entry.Name
            $ui.DialogBody.Text = $words.StopBody -f $target.Stat.count
            $ui.Confirm.Content = $words.StopConfirm
            if ($target.Stat.cleanup_only) {
                $ui.DialogTitle.Text = $words.CleanTitle -f $entry.Name
                $ui.DialogBody.Text = $words.CleanBody -f $target.Stat.count
                $ui.Confirm.Content = $words.Clean
            }
            if ($target.Stat.activity -in 'busy','unknown') {
                $warning = if ($target.Stat.activity -eq 'busy') { $words.BusyWarning } else { $words.UnknownWarning }
                $ui.DialogBody.Text = $warning + [Environment]::NewLine + [Environment]::NewLine + $ui.DialogBody.Text
                $ui.Confirm.Content = $words.Force
            }
        }
        'EnableAuto' { $ui.Confirm.Content = $words.Enable }
        'DisableAuto' { $ui.Confirm.Content = $words.Disable }
        'Add' { $ui.Confirm.Content = $words.Create }
        default { $ui.DialogTitle.Text = $words[$action] + '  /  ' + $entry.Name }
    }
    if ($action -in 'Add','Rename') {
        $ui.Field.Visibility = 'Visible'
        if ($action -eq 'Rename') { $ui.LabelField.Text = $entry.Name }
        $ui.Confirm.IsEnabled = [bool]$ui.LabelField.Text.Trim()
        [void]$ui.LabelField.Focus()
        $ui.LabelField.SelectAll()
    } else {
        $ui.Confirm.IsEnabled = $true
        [void]$ui.Cancel.Focus()
    }
}

function Confirm-Dialog {
    $request = $pendingDialog
    if (-not $request -or $request.Action -in 'Help','More' -or -not $ui.Confirm.IsEnabled) { return }
    $label = $ui.LabelField.Text.Trim()
    Hide-Dialog
    Start-Action $request.Action $request.Target $label
}

function Start-Action($action, $target=$null, $label='', $automatic=$false) {
    if ($Preview) {
        if ($action -eq 'Refresh') { $script:lastUpdate = Get-Date -Format 'HH:mm:ss'; Show-Dashboard }
        else { Show-Notice $words.Demo }
        return
    }
    if ($job) {
        if ($job.Automatic -and -not $automatic) {
            $script:queued = @($action,$target,$label)
            $ui.Dashboard.IsEnabled = $false
        }
        return
    }
    if (-not $automatic) {
        Show-Notice ''
        $ui.Updated.Text = $words.Working
        $ui.Dashboard.IsEnabled = $false
        $ui.Language.IsEnabled = $ui.Help.IsEnabled = $false
    }
    $pipeline = [PowerShell]::Create()
    $pipeline.Runspace = $worker
    # The script is constant. Labels and profile metadata are always separate arguments.
    [void]$pipeline.AddScript({
        param($directory,$operation,$key,$expected,$newName,$activity,$language)
        $ErrorActionPreference = 'Stop'
        if (-not $script:loaded) {
            . (Join-Path $directory 'Desktop-Operations.ps1')
            $script:loaded = $true
        }
        Invoke-DesktopOperation $operation $key $expected $newName $activity $language
    }).AddArgument($PSScriptRoot).AddArgument($action).AddArgument($target.Entry.Id).AddArgument($target.Stat.identity).AddArgument($label).AddArgument($target.Stat.activity).AddArgument($Locale)
    $script:job = [pscustomobject]@{
        Pipeline=$pipeline; Handle=$pipeline.BeginInvoke(); Automatic=$automatic; Action=$action
    }
    $poll.Start()
}

function Complete-Action {
    if (-not $job.Handle.IsCompleted -or $pendingDialog) { return }
    $poll.Stop()
    $auto = $job.Automatic
    try {
        $results = $job.Pipeline.EndInvoke($job.Handle)
        if ($job.Pipeline.HadErrors) { throw $job.Pipeline.Streams.Error[0].Exception }
        $script:model = $results[-1]
        if ($null -eq $model.Entries) { throw $words.UpdateFailed }
        $script:lastUpdate = Get-Date -Format 'HH:mm:ss'
        if ($job.Action -eq 'Add') { $script:filter = 'All' }
        Show-Dashboard
        if ($model.Problem) { Show-Notice $model.Problem $true }
        elseif ($model.Message) { Show-Notice ($words[$model.Message] -f $model.Amount) }
        elseif ($auto -and $script:failedRefresh) { Show-Notice '' }
        $script:failedRefresh = [bool]$model.Problem -and -not $model.Data
    } catch {
        $script:failedRefresh = $true
        $ui.Rows.Children.Clear()
        $script:model = $null
        $script:lastUpdate = ''
        Show-Dashboard
        $ui.Empty.Text = $ui.Updated.Text = $words.UpdateFailed
        Show-Notice $_.Exception.GetBaseException().Message $true
    } finally {
        $job.Pipeline.Dispose()
        $script:job = $null
        $ui.Dashboard.IsEnabled = $true
        $ui.Help.IsEnabled = $ui.Language.IsEnabled = $true
    }
    if ($queued) {
        $next = $queued
        $script:queued = $null
        Start-Action $next[0] $next[1] $next[2]
    }
}

function Initialize-Desktop {
    $script:window = [Windows.Markup.XamlReader]::Parse((Read-Layout 'Desktop.xaml'))
    $script:rowSource = Read-Layout 'ProfileRow.xaml'
    $script:ui = @{}
    foreach ($match in [regex]::Matches((Read-Layout 'Desktop.xaml'),'\bName="(\w+)"')) {
        $name = $match.Groups[1].Value
        $ui[$name] = $window.FindName($name)
    }
    $script:filter = 'All'
    $script:model = $script:job = $script:queued = $script:pendingDialog = $null
    $script:lastUpdate = ''
    Initialize-WindowBounds
    $window.MinHeight = [Math]::Min($window.MinHeight,[Windows.SystemParameters]::WorkArea.Height)
    $window.MinWidth = [Math]::Min($window.MinWidth,[Windows.SystemParameters]::WorkArea.Width)
    $window.Height = [Math]::Min($window.Height,[Windows.SystemParameters]::WorkArea.Height)
    $window.Width = [Math]::Min($window.Width,[Windows.SystemParameters]::WorkArea.Width)
    Add-Ribbon
    Set-Language
    if ($Preview) {
        $ui.PreviewBadge.Visibility = 'Visible'
        $script:model = Get-Sample
        $script:lastUpdate = Get-Date -Format 'HH:mm:ss'
    }
    Show-Dashboard
    $ui.Quit.Add_Click({ $window.Close() })
    $ui.Minimize.Add_Click({ $window.WindowState = 'Minimized' })
    $ui.Maximize.Add_Click({
        $window.WindowState = if ($window.WindowState -eq 'Maximized') { 'Normal' } else { 'Maximized' }
    })
    $window.Add_StateChanged({ Update-CaptionButtons })
    $ui.Language.Add_Click({
        $script:Locale = if ($Locale -eq 'fa') { 'en' } else { 'fa' }
        Set-Language
        Show-Dashboard
    })
    $ui.Help.Add_Click({ Show-Dialog 'Help' })
    $ui.Add.Add_Click({ Show-Dialog 'Add' })
    $ui.Auto.Add_Click({
        if ($model.Data.automatic.enabled) { Show-Dialog 'DisableAuto' } else { Show-Dialog 'EnableAuto' }
    })
    $ui.Cancel.Add_Click({ Hide-Dialog })
    $ui.Confirm.Add_Click({ Confirm-Dialog })
    $ui.LabelField.Add_TextChanged({ $ui.Confirm.IsEnabled = [bool]$ui.LabelField.Text.Trim() })
    $ui.Dismiss.Add_Click({ Show-Notice '' })
    $ui.Refresh.Add_Click({ Start-Action 'Refresh' })
    $ui.Shortcuts.Add_Click({ Show-Dialog 'Shortcuts' })
    $ui.Tools.Add_Click({
        if ($Preview) { Show-Notice $words.Demo; return }
        Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -WorkingDirectory $PSScriptRoot -ArgumentList (
            '-NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "' + (Join-Path $PSScriptRoot 'Codex-Profile-Manager.ps1') + '"')
    })
    foreach ($name in 'All','Running','Background') {
        $ui[$name].Add_Click({
            param($source,$eventArgs)
            $script:filter = $source.Name
            $ui.Scroller.ScrollToTop()
            Show-Dashboard
        })
    }
    $window.Add_PreviewKeyDown({
        param($source,$eventArgs)
        if ($eventArgs.Key -eq 'Escape' -and $pendingDialog) {
            Hide-Dialog
            $eventArgs.Handled = $true
        } elseif ($eventArgs.Key -eq 'Enter' -and $ui.LabelField.IsKeyboardFocused) {
            Confirm-Dialog
            $eventArgs.Handled = $true
        } elseif ($eventArgs.Key -eq 'F5' -and -not $pendingDialog) { Start-Action 'Refresh' }
    })
}

function Start-Worker {
    $script:worker = [runspacefactory]::CreateRunspace()
    $worker.ApartmentState = 'STA'
    $worker.ThreadOptions = 'ReuseThread'
    $worker.Open()
    $script:poll = [Windows.Threading.DispatcherTimer]::new()
    $poll.Interval = [TimeSpan]::FromMilliseconds(150)
    $poll.Add_Tick({ Complete-Action })
    $script:refreshTimer = [Windows.Threading.DispatcherTimer]::new()
    $refreshTimer.Interval = [TimeSpan]::FromSeconds(20)
    $refreshTimer.Add_Tick({
        if (-not $job -and -not $pendingDialog -and $window.WindowState -ne 'Minimized') {
            Start-Action 'Refresh' $null '' $true
        }
    })
    $window.Add_ContentRendered({
        if (-not $refreshTimer.IsEnabled) { Start-Action 'Refresh'; $refreshTimer.Start() }
    })
}

try {
    Initialize-Desktop
    if ($NoShow) { return }
    if (-not $Preview) { Start-Worker }
    [void]$window.ShowDialog()
} catch {
    if ($NoShow) { throw }
    [void][Windows.MessageBox]::Show($_.Exception.GetBaseException().Message,'Codex Profile Manager','OK','Error')
} finally {
    if ($worker) {
        $refreshTimer.Stop()
        $poll.Stop()
        if ($job) { $job.Pipeline.Dispose() }
        $worker.Dispose()
    }
}
