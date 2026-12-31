# Mock scenarios only; no real Codex profile or process is modified.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
foreach ($name in @('Codex-Profile-Manager.ps1','Manager-Core.ps1','Profile-Launch.ps1','Public-Menu.ps1','Memory-Menu.ps1','Console-UI.ps1','Desktop.ps1','Desktop-Operations.ps1','Desktop-Strings.ps1','Smart-Shortcuts.ps1')) {
    $tokens=$null; $errors=$null
    $null=[System.Management.Automation.Language.Parser]::ParseFile((Join-Path $root $name),[ref]$tokens,[ref]$errors)
    if (@($errors).Count) { throw "PowerShell parse error in ${name}: $($errors[0].Message)" }
}
. (Join-Path $root 'Profile-Launch.ps1')
$script:passed=0
function Assert-Equal($actual,$expected,$description) { if ($actual -cne $expected) { throw "$description - expected '$expected', got '$actual'" } }
function Pass($name) { $script:passed++; Write-Host "PASS $name" -ForegroundColor Green }
$native=[pscustomobject]@{ Name='Native'; Id='native'; Mode='Native' }
$second=[pscustomobject]@{ Name='Example'; Id='22222222-2222-4222-8222-222222222222'; Mode='Isolated' }
function New-Row($number,$creation) { [pscustomobject]@{ ProcessId=$number; CreationFileTime=[string]$creation; SessionId=1; ExecutablePath='C:\Mock\ChatGPT.exe' } }
$nativeRow=New-Row 100 10000000
$secondRow=New-Row 200 20000000
$secondSpaceRow=New-Row 201 20100000
$reused=New-Row 200 30000000
Assert-Equal (Test-SameProfileProcess $secondRow $secondRow) $true 'Same process identity'
Assert-Equal (Test-SameProfileProcess $nativeRow $secondRow) $false 'Different profile identity'
Assert-Equal (Test-SameProfileProcess $secondRow $reused) $false 'PID reuse refused'
Pass 'process identity'
# Stub the effectful helpers; all calls are recorded in a fixed sequence.
function State($name, $rows=@()) { [pscustomobject]@{ State=$name; Processes=@($rows) } }
function Reset-Mocks($states, $approve=$true) {
    $script:states = New-Object System.Collections.Queue
    foreach ($item in $states) { $script:states.Enqueue($item) }
    $script:events = New-Object 'System.Collections.Generic.List[string]'
    $script:approve = $approve
    $script:failGuard = $false
}
function Invoke-ManagerEngine { param([string[]]$CommandArgs) if ($script:failGuard) { throw 'Pending restore' }; $script:events.Add('guard:' + $CommandArgs[2]); return @{} }
function Get-ProfileWindowState($entry) { if (-not $script:states.Count) { throw 'Unexpected extra state inspection' }; $script:states.Dequeue() }
function Wait-ProfileWindow($entry) { Get-ProfileWindowState $entry }
function Start-ProfileInstance($entry) { $script:events.Add('start:' + $entry.Id) }
function Confirm-ProfileRestart($entry) { $script:events.Add('confirm:' + $entry.Id); return $script:approve }
function Stop-WindowlessProfileProcess($entry, $expected) { $script:events.Add('stop:' + $entry.Id + ':' + $expected.ProcessId) }
function Write-ProfileWindowResult($entry, $state) { $script:events.Add('window:' + $entry.Id) }
function Check-Events($expected, $label) {
    Assert-Equal ($script:events -join '|') $expected $label
    Assert-Equal $script:states.Count 0 "$label consumed states"
    Pass $label
}
Reset-Mocks @((State 'absent'))
Open-ProfileWindow $native
Check-Events 'guard:native|start:native' 'cold launch'
Reset-Mocks @((State 'focused' @($nativeRow)))
Open-ProfileWindow $native
Check-Events 'guard:native|window:native' 'existing window focus'
Reset-Mocks @((State 'window' @($nativeRow)))
Open-ProfileWindow $native
Check-Events 'guard:native|window:native' 'foreground denied does not restart'
Reset-Mocks @((State 'background' @($nativeRow)),(State 'focused' @($nativeRow)))
Open-ProfileWindow $native
Check-Events 'guard:native|start:native|window:native' 'background normal reopen'
Reset-Mocks @((State 'background' @($nativeRow)),(State 'background' @($nativeRow))) $false
Open-ProfileWindow $native
Check-Events 'guard:native|start:native|confirm:native' 'declining restart closes nothing'
Reset-Mocks @((State 'background' @($nativeRow)),(State 'background' @($nativeRow)),(State 'background' @($nativeRow)),(State 'absent'),(State 'focused' @($nativeRow)))
Open-ProfileWindow $native
Check-Events 'guard:native|start:native|confirm:native|guard:native|stop:native:100|guard:native|start:native|window:native' 'native restart is scoped'
$id = $second.Id
Reset-Mocks @((State 'background' @($secondRow)),(State 'background' @($secondRow)),(State 'background' @($secondRow)),(State 'absent'),(State 'focused' @($secondRow)))
Open-ProfileWindow $second
Check-Events "guard:$id|start:$id|confirm:$id|guard:$id|stop:${id}:200|guard:$id|start:$id|window:$id" 'isolated restart is scoped'
Reset-Mocks @((State 'background' @($nativeRow)),(State 'background' @($nativeRow)),(State 'focused' @($nativeRow)))
Open-ProfileWindow $native
Check-Events 'guard:native|start:native|confirm:native|guard:native|window:native' 'window appearing during prompt is not closed'
Reset-Mocks @((State 'background' @($secondRow)),(State 'background' @($secondRow)),(State 'background' @($reused)))
$failed = $false; try { Open-ProfileWindow $second } catch { $failed = $_.Exception.Message -like '*profile state changed*' }
Assert-Equal $failed $true 'changed process must fail safely'
Check-Events "guard:$id|start:$id|confirm:$id|guard:$id" 'changed PID identity is not closed'
Reset-Mocks @((State 'background' @($secondRow)),(State 'background' @($secondRow,$secondSpaceRow)))
$failed = $false; try { Open-ProfileWindow $second } catch { $failed = $_.Exception.Message -like '*No window was confirmed*' }
Assert-Equal $failed $true 'multiple roots must fail safely'
Check-Events "guard:$id|start:$id" 'ambiguous processes not closed'
Reset-Mocks @((State 'unknown'))
$failed = $false; try { Open-ProfileWindow $second } catch { $failed = $_.Exception.Message -like '*inspected safely*' }
Assert-Equal $failed $true 'unknown state must fail safely'
Check-Events "guard:$id" 'unknown state not closed'
Reset-Mocks @()
$script:failGuard = $true
$failed = $false; try { Open-ProfileWindow $second } catch { $failed = $_.Exception.Message -eq 'Pending restore' }
Assert-Equal $failed $true 'pending restore must block launch'
Check-Events '' 'engine guard remains effective'

function Invoke-ManagerEngine {
    param([string[]]$CommandArgs)
    if ($CommandArgs[0] -eq 'profile-status') { return @{stopped=$true} }
    if ($CommandArgs[0] -ne 'launchable' -or $CommandArgs -notcontains '--confirm-open') { throw 'Unexpected launch' }
    $script:events.Add('approved')
}
function Confirm-ProfileOpen($entry, $language) { $script:events.Add('prompt'); return $script:approve }
Reset-Mocks @() $false
Launch-Profile $native
Check-Events 'prompt' 'declining reopen leaves the profile stopped'
Reset-Mocks @((State 'absent'))
Launch-Profile $native
Check-Events 'prompt|approved|start:native' 'explicit reopen launches once'

function Confirm-MemoryWarning($entry,$system,$language) { $script:events.Add('memory'); return $script:approve }
function Get-ProfileDesktopProcesses($entry) { return @() }
function Invoke-ManagerEngine {
    param([string[]]$CommandArgs)
    if ($CommandArgs[0] -eq 'profile-status') { return @{stopped=$true;system=@{warning='commit'}} }
    if ($CommandArgs[0] -ne 'launchable' -or $CommandArgs -notcontains '--confirm-open') { throw 'Unexpected launch' }
    $script:events.Add('approved')
}
Reset-Mocks @() $false
Launch-Profile $native
Check-Events 'memory' 'Declining low memory keeps Stop and skips launch'
Reset-Mocks @((State 'absent'))
Launch-Profile $native
Check-Events 'memory|approved|start:native' 'Single explicit warning before opening a stopped desktop'

$script:ticket = 'a' * 64
$script:held = $false
function Invoke-ManagerEngine {
    param([string[]]$CommandArgs)
    switch ($CommandArgs[0]) {
        'profile-status' { return @{stopped=$script:held} }
        'memory-report' { return @{automatic=@{enabled=$true}; profiles=@(
            @{id='native';root_identity=('b'*64);state='background';roots=1}
            @{id=$second.Id;root_identity=$script:ticket;state='background';roots=1}
        )} }
        'launchable' {
            if ($CommandArgs[2] -ne $second.Id -or $CommandArgs -contains '--confirm-open') { throw 'Wrong notice target' }
            $script:events.Add('guard:'+$CommandArgs[2])
            return @{}
        }
        default { throw 'Unexpected operation' }
    }
}
Reset-Mocks @((State 'background' @($secondRow)),(State 'focused' @($secondRow)))
Launch-Profile $second -noticeRoot $script:ticket
Check-Events ("guard:{0}|start:{0}|window:{0}" -f $second.Id) 'notification reopens its isolated desktop even with native first'
Reset-Mocks @()
Launch-Profile $second -noticeRoot ('b'*64)
Check-Events '' 'other profile fingerprint cannot open the selected profile'
$script:held=$true
Launch-Profile $second -noticeRoot $script:ticket
Check-Events '' 'an old notice cannot clear a later Stop'
$script:held=$false
Reset-Mocks @((State 'background' @($secondRow)),(State 'background' @($secondRow)))
$refused=$false
try { Launch-Profile $second -noticeRoot $script:ticket } catch { $refused=$_.Exception.Message -like '*still running in the background*' }
Assert-Equal $refused $true 'no forced restart from a notice'
Check-Events ("guard:{0}|start:{0}" -f $second.Id) 'unresponsive notice reopen cannot restart or stop anything'

$script:profiles = @($native,$second)
$script:smartChoice = $second.Id
function Invoke-ManagerEngine {
    param([string[]]$CommandArgs)
    if ($CommandArgs[0] -eq 'memory-report') { return @{smart=@{id=$script:smartChoice};system=@{warning=$script:low};profiles=@(@{id=$script:smartChoice;state=$script:smartState})} }
    if ($CommandArgs[2] -ne $second.Id) { throw 'Wrong Smart profile' }
    switch ($CommandArgs[0]) {
        'launchable' {
            if ($CommandArgs -notcontains '--smart') { throw 'Smart guard required' }
            $script:events.Add('guard')
        }
        'smart-opened' { $script:events.Add('opened') }
        default { throw 'Unexpected operation' }
    }
}
Reset-Mocks @((State 'absent'),(State 'focused' @($secondRow)))
Open-SmartProfile
Check-Events "guard|start:$id|opened|window:$id" 'Smart opens last stopped isolated account and verifies it'
Reset-Mocks @((State 'focused' @($secondRow)))
Open-SmartProfile
Check-Events "guard|opened|window:$id" 'Smart focuses existing profile without restart'
$script:low = 'ram'
$script:smartState = 'absent'
Reset-Mocks @() $false
Open-SmartProfile
Check-Events 'memory' 'Smart cancellation avoids opening another desktop under pressure'
$script:smartState = 'running'
Reset-Mocks @((State 'focused' @($secondRow))) $false
Open-SmartProfile
Check-Events "guard|opened|window:$id" 'Smart can still focus a running profile without a memory prompt'
$script:low = ''
Reset-Mocks @((State 'background' @($secondRow)),(State 'background' @($secondRow)))
$failed=$false
try { Open-SmartProfile } catch { $failed=$_.Exception.Message -like '*No window was confirmed*' }
Assert-Equal $failed $true 'no Smart window'
Check-Events "guard|start:$id" 'Smart failure never restarts, resets Stop or falls back to native'
Reset-Mocks @()
$script:smartChoice='missing'
$failed=$false
try { Open-SmartProfile } catch { $failed=$_.Exception.Message -like '*selection changed*' }
Assert-Equal $failed $true 'unregistered target must fail'
Check-Events '' 'Smart cannot open a removed profile'
. (Join-Path $root 'Console-UI.ps1')
. (Join-Path $root 'Memory-Menu.ps1')
Assert-Equal (Get-DisplayedProfileState ([pscustomobject]@{state='running'})) 'Window open' 'visible desktop'
Assert-Equal (Get-DisplayedProfileState ([pscustomobject]@{state='background'})) 'Background' 'windowless desktop'
Assert-Equal (Get-DisplayedProfileState ([pscustomobject]@{state='absent'})) 'No desktop' 'no desktop, no orphan claim'
Assert-Equal (Get-DisplayedProfileState $null) 'Unknown' 'incomplete data'
Pass 'public dashboard states'
Assert-Equal (Limit-DisplayText 'Example' 10) 'Example' 'short label'
Assert-Equal (Limit-DisplayText 'A very long profile name' 9) 'A very...' 'long label truncated'
Assert-Equal (Limit-DisplayText "Demo`tProfile" 20) 'Demo Profile' 'control character removed'
Assert-Equal (Get-StateColor 'Window open') 'Green' 'open state color'
Write-ProfileDashboard @([pscustomobject]@{Id='sample';Name='A long demo profile name with extra text'}) $null 60
Write-ProfileDashboard @([pscustomobject]@{Id='sample';Name='A long demo profile name with extra text'}) $null 100
Show-ConsolePreview
Pass 'compact and wide preview render without live registry or app'
Write-Host "$script:passed launcher mock checks passed." -ForegroundColor Green
