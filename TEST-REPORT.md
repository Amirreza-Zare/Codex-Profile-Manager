# Desktop preview test report

This local build is based on Public 4.2.1. The checks below were run on Windows using Python 3.13 and Windows PowerShell 5.1.

## Results

- Python discovered 41 tests. 40 passed. The symlink creation test was skipped because this Windows session lacks permission to create symbolic links.
- All 15 PowerShell launcher checks and all 18 WPF dashboard checks passed. Coverage includes layout rendering, Persian right-to-left controls, filters, profile actions, cancellation, preview isolation, incomplete measurements and the asynchronous stop command with a mock backend.
- The Python suite includes 15 simulated stop scenarios. A separate Windows test supplies a simulated profile group made from disposable Python processes. It exercises real process handles and termination, verifies both selected processes exit and checks that a third process stays alive.
- The preview CMD file opened and closed the WPF window. The dashboard worker initialized a temporary registration folder and loaded two status snapshots. A read-only check on a running Codex installation verified foreground and background attribution, including recognized packaged helpers.

## Remaining live checks

No real Codex profile was stopped or restarted during these checks. A disposable authorized profile is still needed to verify the complete sign-in, launch, close, stop, restart and helper shutdown lifecycle on each supported package version. Check that unrelated work remains open. See PUBLICATION-CHECKLIST.md before distribution.

The GitHub workflow was updated. No remote CI result or independent audit is claimed.
