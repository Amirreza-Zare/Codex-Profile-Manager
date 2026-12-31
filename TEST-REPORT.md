# Codex Profile Manager test report

## Profile memory, warnings and window controls

The local Windows run passed 99 Python tests, 29 PowerShell launcher checks and 44 WPF checks. One additional symlink test required privileges unavailable on the test machine.

- Fixtures cover private working sets, shared-memory fallback, PID reuse, conflicting paths and unknown ownership. A Windows test used three disposable processes, simulated profile metadata and real process handles. The target and its detached helper exited. The other process retained its original identity.
- Simulated low RAM and low Windows commit triggered warnings independently. Tests cover cancelling a launch, focusing a running profile and clearing the dashboard warning after memory recovers.
- English and Persian preview windows maximized inside the Windows work area and restored to their original size. The footer stayed above the taskbar and the middle button changed icons.

The live two-profile test was interrupted before the final Stop check. The exit verification above used disposable processes.

## Auto-stop and the 15-second banner

The Windows run passed 90 Python tests, 25 PowerShell launcher checks and 31 WPF checks. One symlink test required privileges unavailable on the test machine. The tests cover helper changes near the deadline, new work during a stability check, monitor recovery, longer accessibility settings and dismissal.

In a live test, the idle profile stopped about 64 seconds after the recorded start of the one-minute grace period, including final checks. The other profile kept the same responsive desktop process. A separate native notification test recorded the Windows timer at 15 seconds and verified the entry in Notification Center at 16.5 seconds. This measures the timer and the presence of the entry. Windows controls actual banner visibility.

## Earlier checks of Smart shortcuts and one-file Windows setup

The Windows x64 run passed 85 Python tests, 25 PowerShell launcher checks and 28 WPF checks. One additional symlink test was skipped because the Windows account lacked symlink privileges. The Python suite also passed with the embedded interpreter.

On this machine, the per-user installer placed the two shortcuts on the desktop and in Start. The taskbar pin was added separately through Explorer. Its target was the Smart launcher with no fixed profile arguments. The real, read-only status check selected the one responsive foreground desktop and reported the two other registrations stopped. The user's Auto-stop setting was unchanged.

A separate test ran copies of the installed executables against three temporary registrations. It used the real selector and launch guard with simulated window discovery and activation. Stopping Account2 last automatically, then Account3 last manually in a separate run, selected the expected profile each time. The other registrations kept their Stop flags. These checks did not close or relaunch a live account.

## Earlier Windows Notification Center checks

The Windows run passed 78 Python tests, 21 launcher checks and 23 dashboard checks. One symlink test required unavailable privileges. A single failed Windows process query is retried once. Repeated failure blocks the stop.

The test tray sent a native notification for a fictional profile. It withdrew the banner about 10.02 seconds after sending and retained one silent entry in Notification Center. Windows reported the entry at 12 and 14 seconds. Cancelling removed it. A separate test invoked the Windows activation callback with the live token and a mock launcher. Only the intended profile and desktop identity reached the launcher. The test measured API timing. Windows controls actual banner visibility.

## Earlier checks with the previous countdown interface

The test closed one idle profile window while another profile was active. The default Codex desktop was closed. With 55 seconds left, the test sent a simulated mouse click to the real countdown window owned by the installed tray monitor.

- The selected profile reopened in its existing process and the timer cleared. The default desktop stayed closed. The second profile retained its responsive window.
- More than 67 seconds after reopening, both profiles were still running and the timer list was empty. Read-only service requests confirmed both sign-ins. The previously indexed conversations remained accessible. No chat messages were sent.
- A separate Windows test displayed two simultaneous notifications with fictional labels and a mock launcher. Clicking one selected only its profile. Dismissing the other triggered no launch. Neither notice took foreground focus.

## Earlier live Auto-stop check in 4.4.0

The test used two registered profiles with the owner's permission. The selected desktop was visible and idle at the initial check. The other desktop was visible and processing a task.

1. The selected window closed between observations. The monitor reported an idle background desktop with a countdown. The test did not issue a manual Stop.
2. The persisted Stop record identified the cause as automatic. The original desktop process exited. The manager found zero matching processes and reported zero working set for the selected registration.
3. Three follow-up checks at roughly 44, 57 and 80 seconds after the recorded stop found no restart. The other profile kept its original desktop process and creation time. Its visible window handle was unchanged across the follow-up checks and Windows reported it as responsive.

This live check verified the outcome. It did not time the interval from the exact window-close event or send a test message. The separate timed check below measured the grace period. No account labels, process identifiers, logs or live screenshots are included.

## 4.4.1 automated checks

The local Windows run used Python 3.13 and Windows PowerShell 5.1. Of 114 checks, 113 passed and one was skipped.

| Suite | Passed | Coverage |
|---|---:|---|
| Python | 69 | Process ownership, verified exit, activity checks, profile registration, concurrent pop-ups, dismissal, duplicate clicks and invalid targets. One additional symlink test required unavailable Windows privileges. |
| PowerShell launcher | 21 | Launch, focus, restart, cancellation, confirmed reopen and refusal to switch profiles or force a restart from a notification |
| WPF dashboard | 23 | English and Persian layouts, preview isolation, status controls, busy-task warning, enabling and disabling the monitor, and the asynchronous Stop action |

Synthetic tests cover active turns, queued work, unreadable status, a task starting during final checks, a reopen at 59 seconds, process changes, and Stop across a rename. A two-profile simulation checks that the idle minute starts after activity ends, and that a returning, windowless desktop is checked again.

## Additional checks and limits

- A timed Windows test used simulated profile metadata and two disposable Python processes. One exited after 60.2 seconds using real process handles. The other stayed alive.
- A separate empty-registry test started the notification area monitor and confirmed that disabling it stopped the monitor.
- Dashboard and notification screenshots use fictional labels and simulated states. The installer previews use the packaged setup interface.
- Forced termination can lose unsaved work. Status metadata cannot cover every task or draft. Detached tools may remain active. A zero working-set estimate does not measure the change in available physical RAM.

See the [earlier manual Stop and Cancel checks](https://github.com/Amirreza-Zare/Codex-Profile-Manager/blob/23ff3dd1f80eddf11ea9701919b09513d3365f94/TEST-REPORT.md) for the original Windows results.
