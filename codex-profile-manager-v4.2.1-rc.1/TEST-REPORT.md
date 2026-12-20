# Test report — Public Edition 4.2.1

## Scope

This is a source release candidate, not an independently audited or Windows-certified application. This update focuses on the console interface, English-only project materials, shortcut regeneration, user help, and a fictional preview. The previous edition's process identity checks, file-storage consent, scoped memory trim, opt-in Auto Boost and explicit close/restart confirmations are retained. User-defined profile names and operating-system error messages may follow the user's language.

## Local validation

- Linux, Python 3.13: `python3.13 -I -B run_tests.py`.
- 25 tests discovered: **24 passed, 1 Windows-only API smoke test skipped, 0 failed**.
- Tests cover registration, isolation, credential/database non-mutation, process ownership and visibility, memory trim limits, trend detection, Auto Boost conditions and consistent Memory Watch labels and compact/wide formatting.
- A PowerShell mock suite includes syntax parsing, launcher restart/identity tests, screen presentation and a fictional preview. It is included for Windows and the GitHub Actions workflow.
- Packaging uses a reviewed source allowlist. No real profile registry, credentials, history, database, generated shortcut, bundled interpreter or runtime is included. Known personal identifiers and common secret patterns were checked.
- The Markdown documentation and report, interface labels, and included test messages are English.

## Not verified locally

Real Windows PowerShell rendering, the packaged Codex Desktop launch/reopen flow, and the Windows-specific API smoke test were not executed here. The CI workflow is provided but has not been run on GitHub. Test on a normal Windows user and disposable authorized profile before publishing as stable, following `PUBLICATION-CHECKLIST.md`.

No project license was selected. No publication or security certification is implied.
