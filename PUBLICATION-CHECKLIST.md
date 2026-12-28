# GitHub publication checklist

Use this checklist with the [test report](TEST-REPORT.md) for the current Windows release.

## Prepared in this package

- The source tree includes only reviewed files. Exclude all profiles, credentials, logs, databases, runtime binaries and generated shortcuts from Git.
- Check the English and Persian instructions, test report, changelog, security and contribution guidance, third-party notices, issue template and Windows CI workflow.
- Limited process metadata and package/SID/session checks; explicit consent for file storage and close/force/restart; conservative opt-in memory trim; no app/network credentials read or transmitted by this manager.

## Release checks

For the optional installer, verify the upstream runtime digest and installed license file. Check that the ZIP contains exactly one Setup executable. Test installation as an ordinary user, a second installation, both launcher targets, and pinning through the Windows shell. Verify the last stopped account with at least three disposable registrations. Confirm the original Store icon still uses its own Windows profile. Inspect the package for profiles, generated links and local paths before publication.

Use the WPF preview and sample notifications with fictional labels for screenshots. Check the images and the final ZIP for personal data. Verify that Auto-stop is off for a new installation, that active or unreadable status blocks it, and that reopening cancels the timer. Check multiple simultaneous notifications and confirm that clicking a one-minute notice restores only its original profile. Check the 15-second banner on short Windows settings and native timing on longer accessibility settings. Confirm that the entry remains available in Notification Center until cancelled or expired and that dismissed notices stay dismissed. Verify that there is no final reminder. Verify a real automatic stop with an idle test profile and check that another profile remains responsive.

Test the Persian and English layouts. With two disposable profiles, close one window, cancel Stop once, then confirm Stop. Check that the selected processes exit, the other window stays usable and reopening restores the original profile. Reopen a window during confirmation to check refusal on changed state.

1. Use a **new private** repository, not a working folder from the old version. Extract source, inspect changes and `git status --short`, and verify no unrelated files or Git history are included. Enable appropriate GitHub secret scanning/push protection and private vulnerability reporting when available. Do not force-add ignored files.
2. Run the GitHub Actions Windows workflow and inspect every result (PowerShell AST/mock checks, Python tests and Win32 self-process smoke). A green CI does not test Codex Desktop itself.
3. On a normal Windows user and disposable authorized profile: install trusted Python, confirm the version, fictional interface preview, narrow and wide dashboard layout, Help, and shortcut regeneration; open native and isolated desktop(s), close/reopen one while the other stays open, verify background state and memory estimates, test manual Boost, opt-in Watch/Auto Boost then quit Watch, decline and confirm Close/Restart, and verify login/history are unchanged. Test denied permissions and app updates. Do not use valuable unfinished work. Record real results in the release notes.
4. Resolve original author permission/attribution and the project license decision separately (not included in this requested work). Verify any added third-party distribution terms. Do not claim OpenAI endorsement or unlimited usage.
5. After these gates pass, publish the reviewed source as a prerelease first. Promote to stable only after real Windows verification. Supply checksums for release archives; do not distribute unverified binaries. Do not publish actual AppData/.codex files, generated shortcuts, snapshots, or logs.

The [test report](TEST-REPORT.md) describes the scope of live Windows verification. Repository settings, licensing and independent security review are separate from functional tests.
