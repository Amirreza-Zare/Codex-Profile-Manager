# Contributing

- Get permission from the project rights holders before redistributing code or accepting licensing contributions. This edition does not choose a license.
- Create a clean working directory; do not develop from the folder containing an actual user's profile data or runtime.
- Keep changes local-only, use documented Windows APIs and normal Codex sign-in; do not add quota circumvention, account-sharing automation, token access, hidden background services, raw chat extraction, or database mutation.
- Use synthetic identifiers, paths and fixtures. Never submit actual credentials, user data, profiles or logs. Review `git status` before commit; the `.gitignore` is an allowlist, and `git add -f` bypasses it.
- Run Python 3.13+ `python -I -B run_tests.py` and the Windows PowerShell mock suite (`Test-Public.cmd` runs both). Add tests for every destructive or resource-control path and test failures/ambiguous ownership. CI is not a substitute for validating the real Desktop app using a disposable authorized test profile.
- Report security issues privately as described in `SECURITY.md`.
