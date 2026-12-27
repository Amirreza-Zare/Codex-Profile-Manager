# Codex Profile Manager

Manage local Codex Desktop profiles on Windows. See which profiles still use RAM after their windows close, then stop them manually or let **Auto-stop** wait for 60 idle seconds.

**[Download v4.4.1 for Windows](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/download/v4.4.1/Codex-Profile-Manager-v4.4.1-Windows.zip)** · [SHA-256](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/download/v4.4.1/SHA256SUMS.txt) · [Installation](#requirements-and-installation) · [Auto-stop](#auto-stop) · [Manual Stop](#stop-a-background-profile) · [نمای فارسی](docs/screenshots/dashboard-fa.png)

![Account2 has about 46 seconds left before Auto-stop. Account3 is running.](docs/screenshots/dashboard-en.png)

*All screenshots use fictional profiles. Run `Preview-Interface.cmd` to explore the dashboard without accessing your accounts.*

## What's new in 4.4.1

**Clicking the countdown now reopens the profile that sent it.** In 4.4.0, Windows could open the default Codex account instead. The manager now displays its own notifications near the taskbar and checks the profile ID and running desktop before reopening.

| Account2 · Auto-stop countdown | Account3 · Activity detected |
|---|---|
| ![Countdown for Account2 with 59 seconds left and a Reopen button](docs/screenshots/notification-countdown-en.png) | ![Account3 has an active task. Auto-stop is paused.](docs/screenshots/notification-busy-en.png) |

- Click the countdown or **Reopen** to restore that window and cancel its timer. Click **×** to dismiss the notice and keep the timer running.
- Each notification has its own target, even when several appear together. A stale notice cannot reopen a stopped or replaced desktop. Clicking a notice cannot force a restart.
- The notification shows the remaining seconds and disappears when you reopen the profile. It does not go into Windows Notification Center.

**Upgrading from 4.4.0?** If the old monitor is running, turn off Auto-stop from its tray menu first. Close the old dashboard, extract the new ZIP into a fresh folder, launch `Open-Codex-Profiles.cmd`, then enable Auto-stop again. Use **Shortcuts** to regenerate launchers for the new folder.

<details>
<summary>فارسی · نمای راست‌به‌چپ و راهنمای توقف پروفایل</summary>

![داشبورد فارسی مدیریت پروفایل‌ها با نمایش مصرف رم و دکمهٔ توقف حساب پس‌زمینه](docs/screenshots/dashboard-fa.png)

<p dir="rtl"><strong>تغییر نسخهٔ ۴٫۴٫۱</strong> — با کلیک روی اعلان شمارش معکوس، همان پروفایل دوباره باز می‌شود. در نسخهٔ قبلی ممکن بود ویندوز حساب پیش‌فرض را باز کند. هر اعلان شناسهٔ پروفایل و پردازش مربوط به خودش را بررسی می‌کند. اعلان قدیمی نمی‌تواند پروفایل متوقف‌شده را باز کند.</p>

| شمارش معکوس | توقف به‌تعویق‌افتاده |
|---|---|
| ![اعلان فارسی بازگشایی حساب نمونه و زمان باقی‌مانده](docs/screenshots/notification-countdown-fa.png) | ![هشدار فارسی ادامهٔ فعالیت و تعویق توقف خودکار](docs/screenshots/notification-busy-fa.png) |

<p dir="rtl">اگر از نسخهٔ ۴٫۴٫۰ استفاده می‌کنید، ابتدا توقف خودکار را از منوی کنار ساعت خاموش کنید و پنل قبلی را ببندید. فایل ZIP را در پوشه‌ای تازه استخراج کنید. به ویندوز ۱۰ یا ۱۱ نسخهٔ ۶۴ بیتی، کدکس دسکتاپ و پایتون ۳٫۱۳ یا جدیدتر نیاز دارید. فایل <code>Open-Codex-Profiles.cmd</code> را اجرا کنید، زبان فارسی را انتخاب کنید و در صورت نیاز میان‌برهای جدید بسازید.</p>

<p dir="rtl"><strong>ابتدا کارتان را ذخیره کنید.</strong> کنار حساب مورد نظر «توقف» را بزنید. نام پروفایل و تعداد پردازش‌ها را بررسی کنید و «توقف پروفایل» را تأیید کنید. این کار ممکن است فعالیت‌های ناتمام را قطع کند. اطلاعات ورود و فایل‌های پروفایل حفظ می‌شوند.</p>

<p dir="rtl">توقف خودکار در نصب تازه خاموش است. برای فعال‌کردن آن، گزینهٔ «توقف خودکار» پایین پنل را بزنید و تأیید کنید. ناظر کنار ساعت ویندوز پس از بستن پنل هم به کار ادامه می‌دهد. بعد از بستن آخرین پنجرهٔ هر پروفایل، یک دقیقه فرصت دارید آن را دوباره باز کنید. کوچک‌کردن پنجره یا بستن یک گفت‌وگو در پنجره‌ای که باز مانده زمان‌سنج را فعال نمی‌کند.</p>

<p dir="rtl">اگر کاری فعال یا در صف باشد یا وضعیت مشخص نباشد، برنامه هشدار می‌دهد و توقف عقب می‌افتد. پس از تأیید بی‌کاری، یک دقیقهٔ کامل از نو شروع می‌شود. روی پیام شمارش معکوس یا «بازگشایی» بزنید تا همان پروفایل باز و توقف لغو شود. دکمهٔ × فقط پیام را می‌بندد. این پیام‌ها در مرکز اعلان ویندوز ذخیره نمی‌شوند.</p>

![هشدار توقف دستی هنگام فعال بودن گفت‌وگو یا کار در صف](docs/screenshots/busy-warning-fa.png)

</details>

## Auto-stop

Auto-stop is off on a fresh install. Save your drafts, select **Auto-stop off** at the bottom of the dashboard, then choose **Enable**. The green dot indicates that the monitor is reporting its status. The dashboard updates its estimate on refresh. The notification counts down in seconds.

| Enable the timer | Review a busy profile | After a verified stop |
|---|---|---|
| [![Enable Auto-stop confirmation](docs/screenshots/enable-auto-stop.png)](docs/screenshots/enable-auto-stop.png) | [![Stop anyway warning when a task is active](docs/screenshots/busy-warning-en.png)](docs/screenshots/busy-warning-en.png) | [![Account2 stopped with zero processes while Account3 stays open](docs/screenshots/stopped-en.png)](docs/screenshots/stopped-en.png) |

The tray monitor stays active after you close the dashboard. Turn it off from the icon menu or the dashboard to cancel all timers. No Windows service or startup task is installed. After signing in to Windows again, use this version of the manager or one of its shortcuts to start the monitor.

- Close the **last window** of a profile to start a 60-second idle period. Minimizing, switching apps or closing a single chat in a visible window leaves the profile running. Reopen to cancel. A background desktop already hidden at startup is left alone unless previously stopped.
- An active turn, queue, active goal or unreadable status postpones the stop. The manager's notification and dashboard labels explain the delay. Once idle, the full minute starts again. Rechecks, high CPU use, lock screens and process changes can lengthen the wait.
- Manual and automatic Stop both remember the profile by ID. Reopening from this manager or its shortcuts asks for confirmation, even after a rename. If another program starts a stopped profile in the background, the monitor checks again after at least 10 seconds before stopping an idle group. It leaves visible windows alone. External launches and older copies of the manager cannot be blocked at the OS level.
- Forced exit can lose unsaved work. Detection uses local status metadata and cannot guarantee that every external tool, unsent draft or newly started task is visible. Manual Stop displays an extra warning for busy or uncertain profiles.

## Dashboard features

| Feature | How to use it |
|---|---|
| Windows dashboard | Double-click `Open-Codex-Profiles.cmd` to open the WPF interface. Switch between English and right-to-left Persian in the title bar. |
| Profile filters | Select **All**, **Running** or **Background**. Use **Open**, **Focus** or **Reopen** to reach a profile's window. |
| Memory overview | Compare system memory, total Codex RAM and the share used by background profiles. Each row shows estimated RAM and a process count. Hover over the RAM value to see private memory. |
| Background stop | Select **Stop** to end one verified background desktop and its recognized helpers after confirmation. |
| Profile tools | Use **Add profile** to create an isolated profile. The **…** menu offers rename, close window, trim memory and registration removal when applicable. **Shortcuts** creates launcher links. |
| Automatic refresh | The dashboard checks status every 20 seconds while open. It pauses when minimized, during a dialog or while an action runs. Press **F5** to refresh immediately. |

In a live Windows check, Auto-stop closed the idle background profile. Repeated checks more than a minute later found zero matching processes and confirmed that the other profile kept its original, responsive window. See the [test report](TEST-REPORT.md) for coverage and limitations. The MSIX launch arrangement is unofficial and can change between Codex versions.

## Stop a background profile

In the example above, **Account2** still uses **1.17 GB** after its window closed. **Account3** has a visible window. To stop only Account2, follow these steps.

1. **Save your work.** A background profile can still be processing a task. A forced exit can interrupt that task and lose unsaved work.
2. Select **Background** and click **Stop** beside Account2. Check the profile name and process count, then choose **Stop profile**.
3. If a chat or queued task is active, choose **Cancel** to let it finish. **Stop anyway** can interrupt it.
4. Wait for the exit confirmation. To use the profile again, choose **Open** and confirm the prompt. Its registration and sign-in files stay on disk.

The manager checks the selected group again before stopping it. If a window appears, the group changes or ownership is uncertain, refresh and review the profile. Once the main process exits, helpers have time to shut down before the manager ends any verified survivors. It checks each selected process for exit before reporting success.

Independent tools and detached workers can remain active. If Windows refuses an exit midway, some processes may already have stopped. Automatic termination requires [Auto-stop](#auto-stop) to be enabled.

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

Memory Watch samples normally every 60 seconds. It flags a stable process group after at least 10 minutes with sustained growth of at least 128 MiB and 20% in private bytes. Auto Boost starts off each session and works only while Watch is open and enabled. It requires at least 85% physical RAM usage, a desktop working set of at least 512 MiB and two low-CPU background samples. It trims at most one candidate per sample with a five-minute cooldown per profile. Memory Watch cannot terminate or restart processes. The separate Auto-stop option controls the tray monitor.

## Privacy and safety

The public edition excludes the private build's cross-account Sync, raw history browsing, Handoff/export, conflict merging, SQLite modifications, plugin or settings synchronization, destructive profile deletion and inspection of process environment memory. It provides no quota or authentication bypass.

This manager does not collect telemetry, contact OpenAI, read process environment memory or open credential files. Activity checks use read-only SQLite queries against local turn, queue and goal metadata. They return only idle, busy or unknown and never request message bodies or chat titles. The manager stores monitor preferences, last stop/open decisions by profile ID and timer status under `%LOCALAPPDATA%\CodexProfileManager\v4`. It queries OS process metadata, same-user/session identity and memory statistics. Raw command lines are parsed transiently and never returned to the dashboard. Windows verifies MSIX package identity for desktop roots. Stop checks package family for each selected process and holds the verified handles across revalidation and exit. It requests termination rights for the selected group only when stopping it. No elevation is requested.

A newly created isolated profile explicitly uses Codex's documented `file` credential-storage preference. Codex stores its own credentials locally; the manager does not copy, display or include them. Protect its `auth.json` like a password, and never publish an AppData folder, `.codex` folder, diagnostics, or generated shortcut. Profiles are separate data directories, **not an OS security boundary** from other programs running as your Windows user. No account is shared, no login is automated, no quota limit is removed, and managed authentication controls are not overridden. Existing isolated settings are checked, not changed; redirected storage or inherited credential overrides cause a refusal. Credentials and important local data remain your responsibility.

Use the official app and sign in only to accounts you are authorized to use, in compliance with applicable [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/) and [European Terms of Use](https://openai.com/policies/eu-terms-of-use/). The manager is provided independently and has not been approved by OpenAI. Links: [Codex authentication](https://learn.chatgpt.com/docs/auth), [Windows working set](https://learn.microsoft.com/windows/win32/memory/working-set), [GetPackageFamilyName](https://learn.microsoft.com/windows/win32/api/appmodel/nf-appmodel-getpackagefamilyname), [GetProcessMemoryInfo](https://learn.microsoft.com/windows/win32/api/psapi/nf-psapi-getprocessmemoryinfo).

## Testing / contributing

Run `Test-Public.cmd` to execute Python, console and WPF tests. The automated suite stops only disposable Python processes launched by the test. It never signs in or stops Codex. The [test report](TEST-REPORT.md) describes separate live verification. See [contribution guidance](CONTRIBUTING.md), [security](SECURITY.md) and the [publication checklist](PUBLICATION-CHECKLIST.md).

The repository is source-only; Python executables are not redistributed. The project licensing decision is left to the original rights holders. Public availability alone does not grant a software license. No third-party or OpenAI endorsement is implied.
