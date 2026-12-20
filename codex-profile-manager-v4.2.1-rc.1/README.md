# Codex Profile Manager — Public Edition 4.2.1

An independent Windows utility for opening locally registered Codex Desktop profiles, managing their windows, and observing their approximate memory usage. It is not an OpenAI product, and the MSIX launch arrangement is unofficial and version-dependent.

> **Release status:** security-focused source release candidate. Python tests have been run on Linux, but the live Windows/Codex flows and PowerShell mock tests need Windows validation before a stable release. See `TEST-REPORT.md` and `PUBLICATION-CHECKLIST.md`.

## What is included

- Open an existing Codex Desktop profile, create an isolated profile, rename or remove its registration (not its data), and generate separate shortcuts.
- Distinguish visible Desktop windows from background Desktop processes. The `no desktop` state does not assert that every CLI or worker has stopped.
- Show estimated per-profile working set and private bytes, plus physical RAM pressure.
- Manual memory trim; an opt-in foreground Watch with a conservative growth heuristic and optional Auto Boost.
- Explicitly confirmed Close and Restart for the selected Desktop only; unrelated or ambiguous processes are not terminated. A forced exit can interrupt unfinished work.

### Not included in this edition

The prior private build's cross-account Sync, raw history/rollout browsing, Handoff/export, conflict merging, direct SQLite modifications, plugin/settings synchronization, destructive profile deletion and direct inspection of other processes' environment memory are **not shipped**. This is intentional. The public edition is not a quota-management or authentication-bypass tool.

## Requirements and installation

1. Windows 10/11 x64, Windows PowerShell 5.1, and the installed Microsoft Store/MSIX `OpenAI.Codex` Desktop app. Other package layouts are not supported.
2. Install a supported **Python 3.13 or newer** from [python.org/downloads/windows](https://www.python.org/downloads/windows/) and make `python.exe` available on PATH. No pip dependencies or runtime download are required by the manager. If necessary, set `CPM_PYTHON` to the full path of a trusted installed `python.exe` in your user environment. The manager refuses the unconfigured Windows Store alias.
3. Extract the source archive into a new local folder (do not mix it with an older edition). Review the files. If Windows marks a reviewed archive as downloaded and execution is blocked, unblock that specific archive before extraction, provided your organization's rules allow it. Do not change global execution policy or request administrator rights. The included launcher uses process-scoped RemoteSigned and respects higher-priority policy.
4. Open `Open-Codex-Profiles.cmd` as your normal, non-elevated user. Select a profile number. `M` → `A` creates a new local registration after acknowledgment. Login takes place only inside the official Codex app. Generated `Codex Public - ... .lnk` shortcuts are placed beside the launcher; copy them to your desktop if desired.

**Upgrading from an earlier edition:** use a new directory. Existing `%LOCALAPPDATA%\CodexProfileManager\profiles.json` registrations and `%USERPROFILE%\.codex` are retained. The public edition reads the registry from that location (legacy email metadata is not returned to the UI) and never imports or copies auth files. Existing compatible isolated configs are used unchanged. Existing credentials may keep working, but session expiry or changes to Codex can require normal login again. Do not delete the old data directories. Do not run old Sync/Restore operations alongside this edition. Pending legacy recovery is blocked, not repaired. Old shortcuts outside the new directory still point to the old edition; replace with the newly generated shortcuts.

## Usage

The dashboard uses English labels, clear window states and compact single-column rows when the console is narrow. Profile labels remain user-defined. A system RAM indicator and the last refresh time help interpret the current snapshot.

To try the interface without opening Codex or reading any local profiles, double-click `Preview-Interface.cmd` or run the following in Windows PowerShell from the extracted folder:

```powershell
.\Codex-Profile-Manager.ps1 -Preview
```

All preview data is fictional; actions are disabled. The live dashboard distinguishes:

| Desktop state | Meaning |
|---|---|
| Window open | A visible matching desktop window has been detected. |
| Background | Matching desktop processes remain, but no visible desktop window was detected. |
| No desktop | No matching desktop root was detected; independent workers may remain. |
| Unknown | Status could not be verified. Refresh before acting. |

The default menu accepts a number or a letter followed by Enter.


| Key | Action |
|---|---|
| Profile number | Open/activate desktop; if normal reopen fails, a confirmed restart may be offered |
| `M` | Add, rename or remove registration only |
| `S` | Regenerate local profile shortcuts in the launcher folder |
| `H` | Open help and learn what the dashboard states mean |
| `F` | Refresh status and approximate RAM/private bytes |
| `B` | Confirm a one-time working-set trim for one profile |
| `W` | Foreground Memory Watch; `A` toggles Auto Boost, `R` resamples, `Q` exits |
| `C` | Close selected desktop; confirmation required |
| `X` | Restart selected desktop; confirmation required |
| `Q` | Exit manager |

A graceful window-close is tried first. If a verified single desktop process remains windowless, `FORCE` confirmation may be requested; **save unfinished work first**. A visible, changed, ambiguous or unidentified process is not forcibly closed. Known surviving descendants defer manual Restart. Independent workers may remain; this utility does not kill them.

### Memory and leak warnings

Manual Boost uses the documented Windows working-set API. It does not repair leaks or free private allocations and may briefly slow the program. Reported working set is an approximate sum of verified Desktop processes and recognized same-package descendants; shared pages can be counted more than once. `*` indicates an incomplete estimate, `--` unavailable.

Watch samples normally every 60 seconds. Growth is flagged only for a stable process group over at least 10 minutes with sustained growth of at least 128 MiB and 20% in private bytes. This is a heuristic, not a diagnosis. Auto Boost starts OFF each session and works only while Watch is open and enabled: 85%+ physical RAM usage; 512 MiB+ desktop working set; two low-CPU background samples; at most one candidate per sample; five-minute per-profile cooldown. Low CPU does not prove a task is idle. No automatic termination or restart and no persistent daemon. Samples are discarded when Watch exits.

## Privacy and safety

This manager does not collect telemetry, contact OpenAI, read process environment memory or open credential files, chat histories or databases. It queries OS process metadata (including command-line flags transiently to identify profiles; raw command lines are not returned or logged), same-user/session identity and memory statistics. Windows verifies MSIX package identity for Desktop roots. It requests limited process-query permissions and quota access only for trim. It does not request elevation.

A newly created isolated profile explicitly uses Codex's documented `file` credential-storage preference. Codex stores its own credentials locally; the manager does not copy, display or include them. Protect its `auth.json` like a password, and never publish an AppData folder, `.codex` folder, diagnostics, or generated shortcut. Profiles are separate data directories, **not an OS security boundary** from other programs running as your Windows user. No account is shared, no login is automated, no quota limit is removed, and managed authentication controls are not overridden. Existing isolated settings are checked, not changed; redirected storage or inherited credential overrides cause a refusal. Credentials and important local data remain your responsibility.

Use the official app and sign in only to accounts you are authorized to use, in compliance with applicable [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/) and [European Terms of Use](https://openai.com/policies/eu-terms-of-use/). The manager is provided independently and has not been approved by OpenAI. Links: [Codex authentication](https://learn.chatgpt.com/docs/auth), [Windows working set](https://learn.microsoft.com/windows/win32/memory/working-set), [GetPackageFamilyName](https://learn.microsoft.com/windows/win32/api/appmodel/nf-appmodel-getpackagefamilyname), [GetProcessMemoryInfo](https://learn.microsoft.com/windows/win32/api/psapi/nf-psapi-getprocessmemoryinfo).

## Testing / contributing

Run `Test-Public.cmd` (no actual Codex login/process mutation) or `python -I -B run_tests.py` and `powershell -NoProfile -File tests/Test-Launcher.ps1`. The included GitHub Actions workflow runs mock tests and a non-destructive Windows self-process API smoke test on Windows CI; it cannot prove the real AppX flow. See `CONTRIBUTING.md`, `SECURITY.md`, `PUBLICATION-CHECKLIST.md` and `TEST-REPORT.md`.

The repository is source-only; Python executables are not redistributed. The project licensing decision is left to the original rights holders. Public availability alone does not grant a software license. No third-party or OpenAI endorsement is implied.
