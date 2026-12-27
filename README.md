# Codex Profile Manager

Manage local Codex Desktop profiles on Windows. Open the window you need, see how much RAM each profile uses, and stop a background profile when you finish working.

**[Download v4.3.0 for Windows](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/download/v4.3.0/Codex-Profile-Manager-v4.3.0-Windows.zip)** · [Installation](#requirements-and-installation) · [Stop a background profile](#stop-a-background-profile) · [Console shortcuts](#console-shortcuts) · [نمای فارسی](docs/screenshots/dashboard-fa.png)

![English dashboard showing system RAM, an inactive profile, a background profile with a Stop button, and a running profile](docs/screenshots/dashboard-en.png)

*Both screenshots use fictional profiles from the built-in preview. Run `Preview-Interface.cmd` to try the controls without accessing your accounts.*

<details>
<summary>فارسی · نمای راست‌به‌چپ و راهنمای توقف پروفایل</summary>

![داشبورد فارسی مدیریت پروفایل‌ها با نمایش مصرف رم و دکمهٔ توقف حساب پس‌زمینه](docs/screenshots/dashboard-fa.png)

<p dir="rtl">برای استفاده از رابط فارسی، فایل <code>Open-Codex-Profiles.cmd</code> را اجرا کنید و از نوار بالای پنجره «فارسی» را انتخاب کنید. اگر پس از بستن پنجرهٔ کدکس، پروفایل هنوز رم مصرف می‌کند، فیلتر «پس‌زمینه» را بزنید.</p>

<p dir="rtl"><strong>ابتدا کارتان را ذخیره کنید.</strong> کنار حساب مورد نظر «توقف» را بزنید. نام پروفایل و تعداد پردازش‌ها را بررسی کنید و «توقف پروفایل» را تأیید کنید. این کار ممکن است فعالیت‌های ناتمام را قطع کند. اطلاعات ورود و فایل‌های پروفایل حفظ می‌شوند.</p>

</details>

## What's new in 4.3.0

| Feature | How to use it |
|---|---|
| Windows dashboard | Double-click `Open-Codex-Profiles.cmd` to open the WPF interface. Switch between English and right-to-left Persian in the title bar. |
| Profile filters | Select **All**, **Running** or **Background**. Use **Open**, **Focus** or **Reopen** to reach a profile's window. |
| Memory overview | Compare system memory, total Codex RAM and the share used by background profiles. Each row shows estimated RAM and a process count. Hover over the RAM value to see private memory. |
| Background stop | Select **Stop** to end one verified background desktop and its recognized helpers after confirmation. |
| Profile tools | Use **Add profile** to create an isolated profile. The **…** menu offers rename, close window, trim memory and registration removal when applicable. **Shortcuts** creates launcher links. |
| Automatic refresh | The dashboard checks status every 20 seconds while open. It pauses when minimized, during a dialog or while an action runs. Press **F5** to refresh immediately. |

Version 4.3.0 is the first stable release with the WPF dashboard. In a live Windows check, the selected background processes exited while another profile's existing window stayed responsive. See the [test report](TEST-REPORT.md) for coverage and limitations. The MSIX launch arrangement is unofficial and can change between Codex versions.

## Stop a background profile

In the example above, **Account2** still uses **1.17 GB** after its window closed. **Account3** has a visible window. To stop only Account2, follow these steps.

1. **Save your work.** A background profile can still be processing a task. A forced exit can interrupt that task and lose unsaved work.
2. Select **Background** and click **Stop** beside Account2. Check the profile name and process count, then choose **Stop profile**.
3. Wait for the exit confirmation. Choose **Open** whenever you want to use that profile again. Its registration and sign-in files stay on disk.

The manager checks the selected group again before stopping it. If a window appears, the group changes or ownership is uncertain, refresh and review the profile. Once the main process exits, helpers have time to shut down before the manager ends any verified survivors. It checks each selected process for exit before reporting success.

Independent tools and detached workers can remain active. If Windows refuses an exit midway, some processes may already have stopped. The manager never stops profiles automatically.

**Prefer to keep the profile running?** Use **… → Trim memory** for a one-time working-set trim. Memory use can grow again.

## Requirements and installation

1. Windows 10/11 x64, Windows PowerShell 5.1, and the installed Microsoft Store/MSIX `OpenAI.Codex` Desktop app. Other package layouts are not supported.
2. Install a supported **Python 3.13 or newer** from [python.org/downloads/windows](https://www.python.org/downloads/windows/) and make `python.exe` available on PATH. No pip dependencies or runtime download are required by the manager. If necessary, set `CPM_PYTHON` to the full path of a trusted installed `python.exe` in your user environment. The manager refuses the unconfigured Windows Store alias.
3. Extract the source archive into a new local folder (do not mix it with an older edition). Review the files. If Windows marks a reviewed archive as downloaded and execution is blocked, unblock that specific archive before extraction, provided your organization's rules allow it. Do not change global execution policy or request administrator rights. The included launcher uses process-scoped RemoteSigned and respects higher-priority policy.
4. Open `Open-Codex-Profiles.cmd` as your normal, non-elevated user. Choose **Open**, **Reopen** or **Focus** beside a profile. **Add profile** creates an isolated registration after acknowledgment. Login takes place only inside the official Codex app. **Shortcuts** generates `Codex Public - ... .lnk` links beside the launcher.

**Upgrading from an earlier edition:** use a new directory. Existing `%LOCALAPPDATA%\CodexProfileManager\profiles.json` registrations and `%USERPROFILE%\.codex` are retained. The public edition reads the registry from that location (legacy email metadata is not returned to the UI) and never imports or copies auth files. Existing compatible isolated configs are used unchanged. Existing credentials may keep working, but session expiry or changes to Codex can require normal login again. Do not delete the old data directories. Do not run old Sync/Restore operations alongside this edition. Pending legacy recovery is blocked, not repaired. Old shortcuts outside the new directory still point to the old edition; replace with the newly generated shortcuts.

## Dashboard and console

**Console tools** opens the original text menu, including Memory Watch and Restart. You can also run `Open-Codex-Profiles.cmd /console`. The dashboard installs no persistent service.

To try the interface without opening Codex or reading any local profiles, double-click `Preview-Interface.cmd` or run one of these commands in Windows PowerShell from the extracted folder.

```powershell
.\Desktop.ps1 -Preview
.\Desktop.ps1 -Preview -Locale fa
.\Codex-Profile-Manager.ps1 -Preview  # console preview
```

The preview lets you explore the controls. It performs no profile operations.

| Desktop state | Meaning |
|---|---|
| Running (Window open in console) | A visible matching desktop window has been detected. |
| Background | Matching desktop processes remain, but no visible desktop window was detected. |
| No desktop | No matching desktop root was detected; independent workers may remain. |
| Unknown | Status could not be verified. Refresh before acting. |

### Console shortcuts

The optional console menu accepts a number or a letter followed by Enter.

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
| `K` | Stop a verified background profile and its recognized helpers after typing STOP |
| `Q` | Exit manager |

For **C** and **X**, the original console flow tries a graceful window close first. If a verified single desktop process remains windowless, `FORCE` confirmation may be requested. Known surviving descendants defer manual Restart. Use **K** for the separate group stop while the desktop root is still present.

### Memory and leak warnings

Manual Boost uses the documented Windows working-set API. It does not repair leaks or free private allocations and may briefly slow the program. Reported working set is an approximate sum of verified Desktop processes and recognized same-package descendants; shared pages can be counted more than once. `*` indicates an incomplete estimate, `--` unavailable.

Watch samples normally every 60 seconds. Growth is flagged only for a stable process group over at least 10 minutes with sustained growth of at least 128 MiB and 20% in private bytes. This is a heuristic, not a diagnosis. Auto Boost starts OFF each session and works only while Watch is open and enabled: 85%+ physical RAM usage; 512 MiB+ desktop working set; two low-CPU background samples; at most one candidate per sample; five-minute per-profile cooldown. Low CPU does not prove a task is idle. No automatic termination or restart and no persistent daemon. Samples are discarded when Watch exits.

## Privacy and safety

The public edition excludes the private build's cross-account Sync, raw history browsing, Handoff/export, conflict merging, SQLite modifications, plugin or settings synchronization, destructive profile deletion and inspection of process environment memory. It provides no quota or authentication bypass.

This manager does not collect telemetry, contact OpenAI, read process environment memory or open credential files, chat histories or databases. It queries OS process metadata, same-user/session identity and memory statistics. Raw command lines are parsed transiently and never returned to the dashboard. Windows verifies MSIX package identity for Desktop roots. Stop checks package family for each selected process and holds the verified handles across revalidation and exit. It requests termination rights for the selected group only when stopping it. Quota access is used for trim. No elevation is requested.

A newly created isolated profile explicitly uses Codex's documented `file` credential-storage preference. Codex stores its own credentials locally; the manager does not copy, display or include them. Protect its `auth.json` like a password, and never publish an AppData folder, `.codex` folder, diagnostics, or generated shortcut. Profiles are separate data directories, **not an OS security boundary** from other programs running as your Windows user. No account is shared, no login is automated, no quota limit is removed, and managed authentication controls are not overridden. Existing isolated settings are checked, not changed; redirected storage or inherited credential overrides cause a refusal. Credentials and important local data remain your responsibility.

Use the official app and sign in only to accounts you are authorized to use, in compliance with applicable [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/) and [European Terms of Use](https://openai.com/policies/eu-terms-of-use/). The manager is provided independently and has not been approved by OpenAI. Links: [Codex authentication](https://learn.chatgpt.com/docs/auth), [Windows working set](https://learn.microsoft.com/windows/win32/memory/working-set), [GetPackageFamilyName](https://learn.microsoft.com/windows/win32/api/appmodel/nf-appmodel-getpackagefamilyname), [GetProcessMemoryInfo](https://learn.microsoft.com/windows/win32/api/psapi/nf-psapi-getprocessmemoryinfo).

## Testing / contributing

Run `Test-Public.cmd` to execute Python, console and WPF tests. Windows tests stop only disposable Python processes launched by the test. No test signs in or stops Codex. See `CONTRIBUTING.md`, `SECURITY.md`, `PUBLICATION-CHECKLIST.md` and `TEST-REPORT.md`.

The repository is source-only; Python executables are not redistributed. The project licensing decision is left to the original rights holders. Public availability alone does not grant a software license. No third-party or OpenAI endorsement is implied.
