# Codex Profile Manager 4.4.0 test report

## Live Auto-stop check on Windows

The test used two registered profiles with the owner's permission. The selected desktop was visible and idle at the initial check. The other desktop was visible and processing a task.

1. The selected window closed between observations. The monitor reported an idle background desktop with a countdown. The test did not issue a manual Stop.
2. The persisted Stop record identified the cause as automatic. The original desktop process exited. The manager found zero matching processes and reported zero working set for the selected registration.
3. Three follow-up checks at roughly 44, 57 and 80 seconds after the recorded stop found no restart. The other profile kept its original desktop process and creation time. Its visible window handle was unchanged across the follow-up checks and Windows reported it as responsive.

This live check verified the outcome. It did not time the interval from the exact window-close event or send a test message. The separate timed check below measured the grace period. No account labels, process identifiers, logs or live screenshots are included.

## Automated checks

The local Windows run used Python 3.13 and Windows PowerShell 5.1. Of 103 checks, 102 passed and one was skipped.

| Suite | Passed | Coverage |
|---|---:|---|
| Python | 62 | Process ownership, verified exit, monitor state, activity metadata and profile registration. One additional symlink test required unavailable Windows privileges. |
| PowerShell launcher | 17 | Launch, focus, restart, refusal on changed identity, cancellation and confirmed reopen |
| WPF dashboard | 23 | English and Persian layouts, preview isolation, status controls, busy-task warning, enabling and disabling the monitor, and the asynchronous Stop action |

Synthetic tests cover active turns, queued work, unreadable status, a task starting during final checks, a reopen at 59 seconds, process changes, and Stop across a rename. A two-profile simulation checks that the idle minute starts after activity ends, and that a returning, windowless desktop is checked again.

## Additional checks and limits

- A timed Windows test used simulated profile metadata and two disposable Python processes. One exited after 60.2 seconds using real process handles. The other stayed alive.
- A separate empty-registry test started the notification area monitor and confirmed that disabling it stopped the monitor.
- All six screenshots were rendered in preview mode using fictional registrations and simulated states.
- Forced termination can lose unsaved work. Status metadata cannot cover every task or draft. Detached tools may remain active. A zero working-set estimate does not measure the change in available physical RAM.

See the [4.3.0 test report](https://github.com/Amirreza-Zare/Codex-Profile-Manager/blob/v4.3.0/TEST-REPORT.md) for the earlier live manual Stop and Cancel checks.
