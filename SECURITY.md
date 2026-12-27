# Security policy

## Scope and limitations

This is an unofficial local Windows companion utility. No security audit, certification, OpenAI endorsement, compatibility guarantee, or proof of leak prevention is claimed. The public release excludes raw history and cross-account data migration. Run as the normal user. Never use this utility to evade service limits or authenticate someone else's account without authorization.

The manager reads OS, profile registration and configuration metadata. It creates a minimal isolated config on explicit consent. It must not read or distribute credentials, chat content or foreign process environment memory. Raw process arguments are transient. Codex creates its own sensitive local authentication state. The same Windows user, elevated administrators and system software may have access. Local filesystem and process races cannot be wholly eliminated. Do not run untrusted source or a tampered Python interpreter.

The activity check uses read-only SQLite connections to local turn, queue and goal tables. It selects status metadata only. Missing stores, unsupported schemas and query errors suspend automatic termination. Unsent drafts and some external work may be undetectable. Windows notifications can display a profile label. They contain no chat text.

## Background stop

Enabling Auto-stop allows the tray monitor to use the same verified group stop after a last-window transition and at least 60 idle seconds. An already stopped profile that reappears silently has a shorter recheck of at least 10 seconds. Visible windows, uncertain ownership, ongoing activity and unavailable activity data block automatic termination. The monitor rechecks activity before exit. A new task could still start after the last check. Turn Auto-stop off in the dashboard or tray menu before leaving important work unattended.

The GUI's Stop button and console K command operate only after explicit confirmation. They pass a profile key and snapshot identity to the engine. There is no arbitrary PID argument. The engine requires one matching desktop root, verified ancestry, package family, Windows user, session and creation time, and checks for visible windows before acting. It opens all required handles before the first exit request and revalidates the group. Independent programs and new processes are never added as targets. The stop uses forced termination, can interrupt unsaved work and cannot roll back a partial exit. Keep other work saved.

## Report responsibly

If private vulnerability reporting is enabled on GitHub, use the repository's **Security → Report a vulnerability** mechanism. If unavailable, contact the repository owner privately through a pre-established channel; do not post security details publicly. Include affected release, Windows/Python/app versions, minimal synthetic reproduction, intended vs actual outcome, and whether a different profile was affected. Do not attach real credentials, process command lines, screenshots of logins, actual database/history files, profile registry, or full diagnostics. The owner should enable private vulnerability reporting before publication and not promise an SLA unless one exists.

If a credential was accidentally disclosed, revoke/rotate or sign out relevant sessions through the official service, review account activity, and remove the secret from Git history; deleting the newest commit alone is insufficient.
