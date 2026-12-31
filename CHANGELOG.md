# Changelog

## Profile memory and low-memory warnings

- Report private working sets when Windows supports them. Show full working sets and private commit in the profile tooltip. Mark the shared-memory fallback explicitly.
- Warn when physical RAM or remaining Windows commit runs low. Ask before starting another desktop, including through ChatGPT Smart.
- Identify detached crash reporters with matching profile paths, package and process metadata. Offer **Clean up** for an isolated profile whose desktop has already exited.
- Keep the dashboard footer inside the monitor work area. Switch the maximize button to the restore icon when maximized.

## Auto-stop and Windows notifications

- Keep the original one-minute deadline when helpers change on the same idle desktop. Verify a new group again before stopping it.
- Show **Waiting for monitor** while the dashboard retries a missing monitor. A disabled monitor stays off.
- Aim for a 15-second Windows banner. Let Windows handle timing when its accessibility setting is 15 seconds or longer.

## ChatGPT Smart and Windows setup

- Add ChatGPT Smart for the desktop and Start. Focus the most recent window or open the last profile stopped after all desktops exit. A marker and a bilingual shortcut dialog preview the current choice.
- Add a per-user Windows x64 installer with an embedded Python runtime and two launchers. The setup ZIP contains one executable.
- Use Windows notifications under the manager’s own name and icon. Keep the one-minute notice available in Notification Center while the timer is valid. A successful automatic stop finishes quietly.
- Keep separate warnings for active work, unknown activity and errors. The full minute starts after the profile becomes idle.
- Retry a failed Windows process query once before reporting a monitoring error. A second failure blocks the stop.

## Earlier changes

The following notes document the development history. Use the [current Windows installer](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/latest) for downloads.

### 4.4.1

- Fixed a notification click that could open the default Codex account. The tray monitor now shows a separate pop-up for each profile and verifies its registration and desktop instance before reopening.
- Added a live countdown with **Reopen** and **×**. Reopening cancels the timer. Dismissing leaves it running.
- Ignore expired, replaced and stopped targets. Notification clicks never trigger a forced restart.
- Added English and Persian screenshots and regression tests for simultaneous alerts, stale targets and dismissal.

### 4.4.0

- Remember Stop across renames and ask before reopening from the dashboard, console or current shortcuts.
- Add an optional 60-second idle timer after the last window closes, with a tray menu, English and Persian notifications and dashboard status.
- Delay automatic exit during active or queued work, uncertain activity and incomplete process checks. Recheck before closing a verified group.
- Recheck idle background launches of previously stopped profiles while the monitor is enabled. Leave visible windows alone.
- Verified a real automatic stop on Windows. The selected desktop exited and the other profile's original window stayed responsive.

### 4.3.0

- Made the WPF dashboard the default launcher with English and Persian layouts, filters, a RAM summary and periodic refresh. The console is still available from the dashboard or through `/console`.
- Added confirmed Stop for windowless profiles and console command K. It verifies group identity, holds handles through exit checks and skips detached programs.
- Included more same-package helpers in profile attribution. Added WPF tests, simulated stop scenarios and a Windows test using disposable Python processes.
- Verified cancellation and confirmed Stop with two live profiles on Windows. The other profile kept its original window and remained responsive. The Stop implementation is unchanged from 4.3.0 RC1.

### 4.2.1

- English-only project documentation and console labels.
- Improved lightweight dashboard: visible vs background states, compact layout for narrow terminals, RAM indicator, timestamp and clearer action groups.
- Added Help, shortcut regeneration and an isolated fictional interface preview. Profile actions are disabled if refreshing the registry fails.
- Improved Memory Watch layout; core launch, profile and boost safeguards remain unchanged.
- Added presentation mock tests; real Windows validation is still required.

### 4.2.0

- A separate, source-only distribution based on 4.1.2. No interpreter binaries, history tools, Sync/Restore engine, or direct remote-process environment access.
- Kept local launch, shortcuts, profile registration, memory monitor, manual trim, opt-in Watch/Auto Boost and user-confirmed close/restart. Refuse an elevated session.
- Profile identity now uses OS package identity, same-user/session checks, parsed arguments, verified parent/creation identity and a limited-access memory API. No raw command lines in the UI JSON bridge.
- Replaced destructive registration removal with metadata-only removal; new isolated config requires explicit acknowledgment; existing configuration is not rewritten. Legacy pending recovery blocks action.
- Removed email prompt and shortcut email descriptions. Source archive and repository allowlist exclude runtime and personal files.
- Added documentation, GitHub Windows CI, privacy/security guide and mock/registry/API smoke tests. Live Windows app validation still required before stable release; no project license selected.
