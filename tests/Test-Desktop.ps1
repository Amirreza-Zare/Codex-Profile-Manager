# WPF tests run without displaying a window. No real manager operation or profile is used.
$ErrorActionPreference = 'Stop'
. (Join-Path (Split-Path -Parent $PSScriptRoot) 'Desktop.ps1') -Preview -NoShow
$script:passed = 0
function Check($condition, $description) {
    if (-not $condition) { throw $description }
    $script:passed++
    Write-Host "PASS $description"
}
function Click-Control($control) {
    if (-not $control.IsEnabled) { throw "Disabled control $($control.Name)" }
    $control.RaiseEvent([Windows.RoutedEventArgs]::new([Windows.Controls.Button]::ClickEvent))
}
function Check-Render($width,$height) {
    $size = [Windows.Size]::new($width,$height)
    $ui.Frame.Measure($size)
    $ui.Frame.Arrange([Windows.Rect]::new($size))
    $ui.Frame.UpdateLayout()
    $image = [Windows.Media.Imaging.RenderTargetBitmap]::new($width,$height,96,96,[Windows.Media.PixelFormats]::Pbgra32)
    $image.Render($ui.Frame)
    Check ($ui.Rows.ActualWidth -gt 680 -and $ui.ListArea.ActualHeight -gt 100) "Dashboard renders $width x $height"
}
Check ($ui.Rows.Children.Count -eq 3) 'Three sample profiles'
Check ($ui.Rows.Children[1].FindName('Stop').IsEnabled) 'Stop available for a known background group'
Check ($ui.Rows.Children[2].FindName('Stop').Visibility -eq 'Collapsed') 'Stop hidden for a visible desktop'
Check ($ui.Rows.Children[0].FindName('Stop').Visibility -eq 'Collapsed') 'Stop hidden when desktop absent'
Check-Render 1030 706
Check ($ui.MemoryWarning.Visibility -eq 'Collapsed') 'Normal memory needs no alert'
$sampleSystem = $script:model.Data.system
$script:model.Data.system = [pscustomobject]@{pressure=67; total=12GB; available=4GB; warning='commit'; commit_used=15752MB; commit_limit=16000MB; commit_free=248MB}
Show-Dashboard
Check ($ui.MemoryWarning.Visibility -eq 'Visible' -and $ui.MemoryWarningText.Text.Contains('248 MB')) 'Low commit warns even with ample available RAM'
Click-Control $ui.Language
Check ($ui.MemoryWarningText.Text.Contains($Persian.MemoryWarning.Split('.')[0])) 'Persian low memory alert'
Check-Render 800 540
Click-Control $ui.Language
$script:model.Data.system = $sampleSystem
Show-Dashboard
Check ($ui.MemoryWarning.Visibility -eq 'Collapsed') 'Warning clears as memory recovers'
Check ($ui.CodexValue.Text -eq (Format-Size 1531MB) -and $ui.BackgroundValue.Text -eq (Format-Size 684MB)) 'Dashboard totals use private working sets'
Check ($ui.Rows.Children[1].FindName('Memory').Text -eq (Format-Size 684MB)) 'Rows use the same RAM metric as totals'
Check ($ui.Rows.Children[1].FindName('Memory').ToolTip.Contains((Format-Size 1203MB))) 'Working set with shared pages available in tooltip'
Click-Control $ui.Maximize
Update-CaptionButtons
Check ($ui.RestoreIcon.Visibility -eq 'Visible' -and $ui.MaximizeIcon.Visibility -eq 'Collapsed') 'Restore icon on maximize'
Click-Control $ui.Maximize
Update-CaptionButtons
Check ($ui.RestoreIcon.Visibility -eq 'Collapsed' -and $ui.MaximizeIcon.Visibility -eq 'Visible') 'Maximize icon after restore'
$script:model.Data.profiles[1] = [pscustomobject]@{id='sample-2';state='absent';count=1;measured=1;ram=1MB;working=10MB;private=8MB;roots=0;identity='sample';detached=1;cleanup_only=$true}
Show-Dashboard
Check ($ui.BackgroundValue.Text -eq (Format-Size 1MB) -and $ui.Rows.Children[1].FindName('Status').Text -eq $words.HelperOnly) 'Detached helper is still visible in RAM totals'
Check ($ui.CodexDetail.Text -eq $words.ActiveOne -and $ui.BackgroundDetail.Text -eq $words.HelperOnly) 'Leftovers do not count as active desktops'
Click-Control $ui.Rows.Children[1].FindName('Stop')
Check ($ui.Confirm.Content -eq $words.Clean) 'Detached cleanup requires explicit review'
Click-Control $ui.Cancel
$script:model = Get-Sample
Show-Dashboard
Check ($ui.Rows.Children[2].FindName('SmartBadge').Visibility -eq 'Visible' -and $ui.Rows.Children[0].FindName('SmartBadge').Visibility -eq 'Collapsed') 'Only the current Smart target is marked'
Click-Control $ui.Shortcuts
Check ($ui.DialogBody.Text.Contains('Account3') -and $pendingDialog.Action -eq 'SmartLinks') 'Smart shortcut previews the selected profile'
Click-Control $ui.Confirm
Check ($ui.NoticeText.Text -eq $words.Demo -and -not $job) 'Preview cannot install shortcuts'
Click-Control $ui.Dismiss
Click-Control $ui.Background
Check ($ui.Rows.Children.Count -eq 1) 'Background filter'
Click-Control $ui.Rows.Children[0].FindName('Stop')
Check ($pendingDialog.Action -eq 'Stop' -and $ui.DialogTitle.Text.Contains('Account2')) 'Confirmation bound to selected profile'
Click-Control $ui.Cancel
Check (-not $pendingDialog -and $ui.Dashboard.IsEnabled) 'Cancellation restores dashboard'
Click-Control $ui.Rows.Children[0].FindName('Stop')
Click-Control $ui.Confirm
Check ($ui.NoticeText.Text -eq $words.Demo -and -not $job) 'Preview cannot run Stop'
Click-Control $ui.Dismiss
Click-Control $ui.All
Click-Control $ui.Language
Check ($ui.Screen.FlowDirection -eq 'RightToLeft' -and $ui.AddLabel.Text -eq $Persian.Add) 'Persian layout'
Check-Render 800 540
Click-Control $ui.Shortcuts
Check ($ui.Confirm.Content -eq $Persian.SmartLinks -and $ui.DialogBody.Text.Contains('Account3')) 'Persian Smart dialog'
Click-Control $ui.Options.Children[0]
Check ($ui.NoticeText.Text -eq $words.Demo -and -not $job) 'Individual profile shortcuts remain available'
Click-Control $ui.Dismiss
Click-Control $ui.Add
Check (-not $ui.Confirm.IsEnabled) 'Cannot add blank profile'
$ui.LabelField.Text = 'Example'
Check ($ui.Confirm.IsEnabled) 'Label enables create'
Click-Control $ui.Cancel
Click-Control $ui.Rows.Children[0].FindName('More')
Click-Control $ui.Options.Children[0]
Check ($pendingDialog.Action -eq 'Rename' -and $ui.LabelField.Text -eq 'Existing Codex') 'Rename uses the selected label'
Click-Control $ui.Cancel
Click-Control $ui.Language
$script:model.Data.profiles[1] | Add-Member NoteProperty partial $true
Show-Dashboard
Check (-not $ui.Rows.Children[1].FindName('Stop').IsEnabled) 'Incomplete estimates block Stop'
$script:model = [pscustomobject]@{Entries=@(); Data=$null}
Show-Dashboard
Check ($ui.Empty.Text -eq $words.First) 'Empty registrations view'
Click-Control $ui.Auto
Check ($pendingDialog.Action -eq 'EnableAuto') 'Auto-stop requires explicit opt-in'
Click-Control $ui.Confirm
Check (-not $job -and $ui.NoticeText.Text -eq $words.Demo) 'Preview cannot enable monitoring'
Click-Control $ui.Dismiss
$script:model=Get-Sample
$script:model.Data.profiles[1] | Add-Member NoteProperty activity 'busy'
Show-Dashboard
Click-Control $ui.Rows.Children[1].FindName('Stop')
Check ($ui.DialogBody.Text.Contains($words.BusyWarning) -and $ui.Confirm.Content -eq $words.Force) 'Busy task warning before manual Stop'
Click-Control $ui.Cancel

# Exercise the real asynchronous bridge using a local operation stub in the worker.
function Wait-Operation {
    if (-not $job.Handle.AsyncWaitHandle.WaitOne(8000)) { throw 'Worker timeout' }
    Complete-Action
    if ($script:failedRefresh) { throw $ui.NoticeText.Text }
}
Start-Worker
try {
    $worker.SessionStateProxy.SetVariable('sample',(Get-Sample))
    $ps = [PowerShell]::Create()
    $ps.Runspace = $worker
    try {
        $null = $ps.AddScript({
            param($dir)
            . (Join-Path $dir 'Desktop-Operations.ps1')
            $script:loaded = $true
            $script:ready = $true
            $script:monitorRetryAt = [DateTime]::MinValue
            $script:monitorRetries = 0
            function Invoke-ManagerEngine {
                param([string[]]$CommandArgs)
                switch ($CommandArgs[0]) {
                    'profiles' { $sample.Entries }
                    'init' { $script:monitorRetries++; $sample.Entries }
                    'memory-report' { $sample.Data }
                    'manageable' { return }
                    'auto-stop' {
                        if ($CommandArgs[2] -notin 'on','off' -or $CommandArgs[4] -ne 'en') { throw 'Unexpected monitor arguments' }
                        $sample.Data | Add-Member NoteProperty automatic ([pscustomobject]@{enabled=($CommandArgs[2] -eq 'on');running=$true}) -Force
                        return
                    }
                    'stop-background' {
                        if (($CommandArgs -join '|') -cne ('stop-background|--profile|sample-2|--expected|' + ('a'*64))) {
                            throw 'Wrong stop arguments'
                        }
                        return [pscustomobject]@{exited=12}
                    }
                    default { throw 'Unexpected operation in fixture' }
                }
            }
        }).AddArgument((Split-Path -Parent $PSScriptRoot)).Invoke()
        if ($ps.HadErrors) { throw $ps.Streams.Error[0] }
    } finally { $ps.Dispose() }
    $script:Preview = $false
    Start-Action 'Refresh'
    Wait-Operation
    Check ($ui.Rows.Children.Count -eq 3) 'Async dashboard refresh'
    $script:model.Data.profiles[1].identity = 'a'*64
    Click-Control $ui.Rows.Children[1].FindName('Stop')
    Click-Control $ui.Confirm
    Wait-Operation
    Check ($ui.NoticeText.Text -eq ($words.Stopped -f 12)) "Scoped stop command and result: $($ui.NoticeText.Text)"
    Click-Control $ui.Auto
    Click-Control $ui.Confirm
    Wait-Operation
    Check ($ui.AutoLabel.Text -eq $words.AutoOn) 'Opt-in reaches worker and updates status'
    $script:model.Data.automatic.running = $false
    $worker.SessionStateProxy.SetVariable('monitorRetryAt',[DateTime]::MinValue)
    Start-Action 'Refresh'
    Wait-Operation
    Check ($ui.AutoLabel.Text -eq $words.AutoPending) 'Missing heartbeat does not report active protection'
    Start-Action 'Refresh'
    Wait-Operation
    Check ($worker.SessionStateProxy.GetVariable('monitorRetries') -eq 1) 'Retry a missing monitor once and throttle subsequent refreshes'
    Click-Control $ui.Auto
    Click-Control $ui.Confirm
    Wait-Operation
    Check ($ui.AutoLabel.Text -eq $words.AutoOff) 'Disable monitor from dashboard'
    $worker.SessionStateProxy.SetVariable('monitorRetryAt',[DateTime]::MinValue)
    Start-Action 'Refresh'
    Wait-Operation
    Check ($worker.SessionStateProxy.GetVariable('monitorRetries') -eq 1) 'Never retry when monitoring is disabled'
} finally {
    $poll.Stop()
    $refreshTimer.Stop()
    $worker.Dispose()
}
Write-Host "$script:passed desktop checks passed."
