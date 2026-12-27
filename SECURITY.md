# Security policy

## Scope and limitations

This is an unofficial local Windows companion utility. No security audit, certification, OpenAI endorsement, compatibility guarantee, or proof of leak prevention is claimed. The public release candidate does not include raw history or cross-account data migration. Run as the normal user. Never use this utility to evade service limits or authenticate someone else's account without authorization.

The manager reads OS metadata and existing profile registration/configuration metadata, and creates a minimal new isolated config on explicit consent. It must not read or distribute credentials, chat content, databases or foreign process environment memory. Raw process arguments are transient; they are not shown in the UI or stored. The app creates its own local auth state. File-based credential storage is sensitive and directories are not a security sandbox. The same Windows user, elevated administrators and system software may have access. Local filesystem and process races cannot be wholly eliminated; the tool fails closed on detected ambiguity, and never force-closes a visible or changed desktop. Do not run untrusted source or a tampered Python interpreter. No auto-downloads or automatic termination are provided.

## Background stop

The GUI's Stop button and console K command operate only after explicit confirmation. They pass a profile key and snapshot identity to the engine. There is no arbitrary PID argument. The engine requires one matching desktop root, verified ancestry, package family, Windows user, session and creation time, and checks for visible windows before acting. It opens all required handles before the first exit request and revalidates the group. Independent programs and new processes are never added as targets. The stop uses forced termination, can interrupt unsaved work and cannot roll back a partial exit. Keep other work saved.

## Report responsibly

If private vulnerability reporting is enabled on GitHub, use the repository's **Security → Report a vulnerability** mechanism. If unavailable, contact the repository owner privately through a pre-established channel; do not post security details publicly. Include affected release, Windows/Python/app versions, minimal synthetic reproduction, intended vs actual outcome, and whether a different profile was affected. Do not attach real credentials, process command lines, screenshots of logins, actual database/history files, profile registry, or full diagnostics. The owner should enable private vulnerability reporting before publication and not promise an SLA unless one exists.

If a credential was accidentally disclosed, revoke/rotate or sign out relevant sessions through the official service, review account activity, and remove the secret from Git history; deleting the newest commit alone is insufficient.
