# Codex Profile Manager 4.3.0 test report

These checks ran on Windows with Python 3.13 and Windows PowerShell 5.1. The 4.3.0 release uses the same dashboard and Stop implementation as 4.3.0 RC1.

## Results

- Python discovered 41 tests. 40 passed. The symlink creation test was skipped because this Windows session lacks permission to create symbolic links.
- All 15 PowerShell launcher checks and all 18 WPF dashboard checks passed. Coverage includes layout rendering, Persian right-to-left controls, filters, profile actions, cancellation, preview isolation, incomplete measurements and the asynchronous stop command with a mock backend.
- The Python suite includes 15 simulated stop scenarios. A separate Windows test supplies a simulated profile group made from disposable Python processes. It exercises real process handles and termination, verifies both selected processes exit and checks that a third process stays alive.
- The preview CMD file opened and closed the WPF window. The dashboard worker initialized a temporary registration folder and loaded two status snapshots. A read-only check on a running Codex installation verified foreground and background attribution, including recognized packaged helpers.

## Live background stop

With permission, a local test invoked the WPF button handlers and real manager backend against two registered profiles. The test identified a windowless desktop and a separate desktop with a visible, responsive window. It verified that the two sets of process IDs were disjoint before proceeding.

1. Cancelling the confirmation left the selected processes alive.
2. Confirming Stop ended every selected process. The test verified exit against the original process IDs and creation times. Repeated checks spanning more than 30 seconds showed zero matching processes and no working set attributed to that profile.
3. The second profile retained its desktop process, creation time and window handle. The window remained responsive and its app server stayed active. Helper counts can change during normal activity.

## Scope

The test left the selected profile stopped. It did not exercise sign-in, reopening that profile, or every possible helper or Codex version. Unrelated or detached workers are outside the stop group. A zero working-set estimate does not measure the change in available physical RAM. No independent audit is claimed.
