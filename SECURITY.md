# Security policy

## Scope and limitations

This is an unofficial local Windows companion utility. No security audit, certification, OpenAI endorsement, compatibility guarantee, or proof of leak prevention is claimed. The public release excludes raw history and cross-account data migration. Run as the normal user. Never use this utility to evade service limits or authenticate someone else's account without authorization.

The manager reads OS, profile registration and configuration metadata. It creates a minimal isolated config on explicit consent. It must not read or distribute credentials, chat content or foreign process environment memory. Raw process arguments are transient. Codex creates its own sensitive local authentication state. The same Windows user, elevated administrators and system software may have access. Local filesystem and process races cannot be wholly eliminated. Do not run untrusted source or a tampered Python interpreter.

The activity check uses read-only SQLite connections to local turn, queue and goal tables. It selects status metadata only. Missing stores, unsupported schemas and query errors suspend automatic termination. Unsent drafts and some external work may be undetectable. Windows notifications can display a profile label and a generic message, including on the lock screen if Windows allows it. They contain no chat text. The sender is registered under the current user's Software\Classes\AppUserModelId\CodexProfileManager.Desktop key. The click handler runs only in the tray process. It accepts a temporary token bound to a specific notice and rechecks the background desktop before reopening. No startup task or URL handler is installed.

## Smart shortcuts

The Smart launcher has no fixed profile ID. It checks the current choice again under the manager lock and uses the per-profile launch mutex. A click authorizes opening that one profile, including a stopped profile. Its Stop flag is cleared only after a visible desktop is confirmed. An ambiguous selection aborts the launch. The optional monitor records a foreground profile ID, desktop identity and observation time in the existing local status file. It does not record window titles. The Windows Store registration and sign-in stores are unchanged.

The offline installer is an unsigned per-user build. Verify the source and build provenance before running it. The bundled Python runtime is pinned at build time. Update by building a fresh installer with a verified release when security updates are needed.

## Background stop

Enabling Auto-stop allows the tray monitor to use the same verified group stop after a last-window transition and at least 60 idle seconds. An already stopped profile that reappears silently has a shorter recheck of at least 10 seconds. Visible windows, uncertain ownership, ongoing activity and unavailable activity data block automatic termination. The monitor rechecks activity before exit. A new task could still start after the last check. Turn Auto-stop off in the dashboard or tray menu before leaving important work unattended.

The GUI's Stop button and console K command operate only after explicit confirmation. They pass a profile key and snapshot identity to the engine. There is no arbitrary PID argument. A desktop stop requires one matching root, verified ancestry, package family, Windows user, session and creation time. The engine checks for visible windows, pins the required process handles and revalidates the group before requesting exit.

An isolated profile can also own a detached Crashpad reporter whose parent has exited. Attribution requires the official packaged executable, the crash reporter process type, a matching user-data directory and its matching Crashpad database path. When only these reporters remain, **Clean up** can close the verified group after confirmation without changing the Stop history. Detached reporters do not confer ownership on descendants. Independent programs and new processes are never added as targets. Forced termination can interrupt unsaved work and cannot roll back a partial exit. Keep other work saved.

## Report responsibly

If private vulnerability reporting is enabled on GitHub, use the repository's **Security → Report a vulnerability** mechanism. If unavailable, contact the repository owner privately through a pre-established channel; do not post security details publicly. Include affected release, Windows/Python/app versions, minimal synthetic reproduction, intended vs actual outcome, and whether a different profile was affected. Do not attach real credentials, process command lines, screenshots of logins, actual database/history files, profile registry, or full diagnostics. The owner should enable private vulnerability reporting before publication and not promise an SLA unless one exists.

If a credential was accidentally disclosed, revoke/rotate or sign out relevant sessions through the official service, review account activity, and remove the secret from Git history; deleting the newest commit alone is insufficient.
