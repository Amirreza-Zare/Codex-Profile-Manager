# Codex Profile Manager

Switch between local Codex Desktop profiles on Windows, see which ones still use memory and stop a background profile when you are finished. **ChatGPT Smart** brings back your most recent window. If every profile is stopped, it opens the last one stopped.

**[Download the Windows installer ZIP](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/latest/download/Codex-Profile-Manager-Windows.zip)** · [SHA-256 checksums](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/latest/download/SHA256SUMS.txt) · [Release notes](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/latest) · [راهنمای فارسی](#persian)

![The purple sparkle marks Account3 as the Smart choice. Account2 is using 1.17 GB in the background.](docs/screenshots/dashboard-en.png)

*All screenshots use fictional profiles. This independent Windows utility works with the official Codex desktop app.*

### What changed

**[Auto-stop and Windows notifications](#auto-stop-and-windows-notifications)** now keep the original 60-second deadline when an idle profile's helper processes change. The Windows banner stays visible for about 15 seconds. The dashboard also shows when it is waiting for the monitor and retries automatically.

## Install on Windows

Use Windows 10 or 11 x64 with Windows PowerShell 5.1 and the Microsoft Store/MSIX `OpenAI.Codex` desktop app installed. Setup includes Python and runs under your Windows account.

1. Download **Codex-Profile-Manager-Windows.zip** above. The ZIP contains just **Codex-Profile-Manager-Setup.exe**.
2. Extract the file, run it as your normal user and choose **Install and open**. Choose **فارسی** on the installer for the Persian interface.
3. Open **Codex Profile Manager** to add a profile or choose one yourself. Complete any sign-in inside the official app.
4. Use **ChatGPT Smart** on your desktop or in Start for everyday launches. To keep it on the taskbar, right-click the shortcut and choose **Pin to taskbar**. On some Windows menus, select **Show more options** first.

<p align="center">
  <img src="docs/screenshots/setup-en.png" width="460" alt="The English installer with the Install and open button">
</p>

The installer is unsigned. You can compare the ZIP's SHA-256 with the [published checksums](https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/latest/download/SHA256SUMS.txt) using `Get-FileHash .\Codex-Profile-Manager-Windows.zip -Algorithm SHA256` in PowerShell.

## ChatGPT Smart

Look for the **purple sparkle** next to a profile name. It shows the choice at the last dashboard refresh. Press **F5** for an update. Smart checks again when you click it.

| What is open? | What Smart does |
|---|---|
| One or more visible windows | Focuses the most recent matching window using Windows foreground and window order. |
| Only background profiles | Reopens the most recently used eligible profile. The optional tray monitor remembers foreground changes. Without it, Smart uses recorded launches. |
| All profiles stopped | Opens the last profile stopped manually or by Auto-stop. A repeated cleanup of a returning process does not change this order. |
| No recorded history | Starts with the registered Windows profile, or the only available profile. |
| Missing or conflicting information | Stops the launch and asks you to choose a profile in the manager. |

In the example, Account3 is running in the first screenshot. After both profiles stop, Account2 gets the sparkle because it stopped last. A click on Smart opens Account2. Account3 stays stopped.

| See the current choice | After both profiles stop |
|---|---|
| [![Smart shortcut settings select Account3](docs/screenshots/smart-en.png)](docs/screenshots/smart-en.png) | [![Account2 is selected with both profiles stopped](docs/screenshots/smart-stopped.png)](docs/screenshots/smart-stopped.png) |

Clicking **ChatGPT Smart** explicitly requests a reopen, so it can open the selected stopped profile without an extra prompt. It verifies the window before clearing the Stop flag. It never forces a restart. The **original Store icon** still opens the Windows profile. Each profile keeps its sign-in, chats and local settings in its own location.

Use **Shortcuts → Create Smart shortcut** to restore the desktop and Start links. For a fixed destination, choose **Create separate shortcuts for all profiles**.

## Auto-stop and Windows notifications

**Auto-stop is off on a fresh install.** To enable it, select **Auto-stop off → Enable** at the bottom of the dashboard. A tray monitor stays active when you close the manager.

- Close the last window of a profile. Minimizing the window or closing one conversation in an open window keeps the profile running.
- If a task is active, queued or cannot be verified, the monitor warns you and waits. Once the profile is idle, a full **60 seconds** must pass before it can stop.
- Windows receives one static notice at the start of the minute. The banner targets **about 15 seconds**. If your Windows accessibility setting already allows 15 seconds or longer, Windows handles the timing. The manager leaves system settings unchanged. The notice stays in Notification Center until dismissed, reopened or expired.
- Click the notice or **Reopen** to restore that specific profile and cancel the timer. Dismissing the notice leaves the timer running. There is no final reminder or success alert.

| Sample idle notice | Sample active-task warning |
|---|---|
| ![Account2 gets one minute to reopen](docs/screenshots/notification-countdown-en.png) | ![Account3 waits until its task finishes](docs/screenshots/notification-busy-en.png) |

### If a profile stays in the background

The dashboard shows the remaining time. If a helper process exits or restarts while the same profile stays idle, the minute continues. If that happens right at the deadline, the monitor waits at least two seconds to verify that the process list has settled. A locked screen, heavy CPU use or an incomplete activity check can extend the wait. Visible windows stay open.

- A green **Auto-stop 60s** indicator confirms that the monitor is running. If you see **Waiting for monitor**, leave the dashboard open while it retries.
- If the profile was already in the background when monitoring started, select **Reopen** and close its last window. The monitor needs to see the window open first.
- A previously stopped profile that silently returns in the background receives an idle recheck after at least 10 seconds.

You can disable monitoring from the tray or dashboard. After signing in to Windows again, open the manager or use one of its shortcuts to start the enabled monitor. The installer creates no startup task or service.

## Stop a background profile

**Save drafts and check for unfinished work before stopping.** Select **Background → Stop**, check the name and process count, then select **Stop profile**. If the warning says a task is active, choose **Cancel** to let it finish. **Stop anyway** forces exit and may lose work.

| Enable Auto-stop | Check an active task | Verify a stop |
|---|---|---|
| [![Review Auto-stop before enabling it](docs/screenshots/enable-auto-stop.png)](docs/screenshots/enable-auto-stop.png) | [![Cancel or stop a busy profile](docs/screenshots/busy-warning-en.png)](docs/screenshots/busy-warning-en.png) | [![Account2 has zero matching processes and Account3 stays open](docs/screenshots/stopped-en.png)](docs/screenshots/stopped-en.png) |

The manager rechecks ownership, process identities and window visibility before a stop. A changed group or uncertain match blocks the action. Independent tools can remain active. If Windows refuses an exit midway, some processes may already have stopped. To reopen a stopped profile by name, choose **Open** and confirm. Renaming a profile preserves its Stop status.

<a id="persian"></a>

## راهنمای فارسی

<p dir="rtl"><a href="https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/latest/download/Codex-Profile-Manager-Windows.zip"><strong>دانلود فایل نصب ویندوز</strong></a> · <a href="https://github.com/Amirreza-Zare/Codex-Profile-Manager/releases/latest/download/SHA256SUMS.txt">بررسی صحت فایل</a></p>

<p dir="rtl">برنامهٔ رسمی Codex باید از قبل روی ویندوز ۱۰ یا ۱۱ نسخهٔ ۶۴ بیتی نصب باشد. فایل ZIP را از لینک بالا بگیرید. تنها فایل داخل آن را استخراج و اجرا کنید، «فارسی» را بزنید و «نصب و اجرا» را انتخاب کنید. نصب‌کننده بدون دسترسی مدیر سیستم اجرا می‌شود و پایتون را همراه دارد. این فایل امضای دیجیتال ندارد.</p>

<p align="center"><img src="docs/screenshots/setup-fa.png" width="460" alt="پنجرهٔ فارسی نصب برنامه"></p>

<p dir="rtl">بعد از نصب، دو میان‌بر روی دسکتاپ و در منوی Start دارید. برای افزودن حساب، بررسی مصرف رم یا انتخاب مستقیم یک پروفایل، <strong>Codex Profile Manager</strong> را باز کنید. برای برگشت به آخرین حساب از <strong>ChatGPT Smart</strong> استفاده کنید. برای پین کردن همین میان‌بر روی نوار وظیفه، روی آن راست‌کلیک کنید و <strong>Pin to taskbar</strong> را بزنید.</p>

![ستارهٔ بنفش کنار حساب نمونهٔ انتخاب‌شده و وضعیت فعالیت حساب دیگر](docs/screenshots/dashboard-fa.png)

<p dir="rtl"><strong>ستارهٔ بنفش</strong> کنار نام پروفایل، انتخاب فعلی Smart را نشان می‌دهد. اگر چند پنجره باز باشند، آخرین پنجرهٔ فعال در اولویت است. اگر فقط حساب‌های پس‌زمینه باقی مانده باشند، ناظر آخرین پنجرهٔ استفاده‌شده را در نظر می‌گیرد. وقتی ناظر خاموش است، آخرین اجرای ثبت‌شده ملاک است.</p>

<p dir="rtl">اگر همهٔ حساب‌ها متوقف باشند، آخرین حسابی که دستی یا خودکار متوقف شده باز می‌شود. کلیک روی Smart خودش تأیید بازگشایی حساب انتخابی است. آیکون اصلی برنامه در ویندوز همچنان به پروفایل ویندوز متصل است. اطلاعات ورود و چت‌ها جابه‌جا نمی‌شوند.</p>

![پنجرهٔ ساخت میان‌بر هوشمند و نمایش حساب نمونهٔ منتخب](docs/screenshots/smart-fa.png)

### توقف خودکار و اعلان ویندوز

<p dir="rtl"><strong>توقف خودکار</strong> در اولین نصب خاموش است. آن را از پایین پنل فعال کنید. نشان سبز یعنی ناظر فعال است. اگر «در انتظار ناظر» را دیدید، پنل را باز بگذارید تا دوباره تلاش کند. اگر پروفایل از قبل در پس‌زمینه بوده، یک‌بار آن را باز کنید و آخرین پنجره‌اش را ببندید.</p>

<p dir="rtl">اگر هنگام پاسخ‌دادن کدکس آخرین پنجره را ببندید، ناظر هشدار می‌دهد و تا پایان کار و تأیید بی‌کاری صبر می‌کند. سپس مهلت کامل <strong>۶۰ ثانیه‌ای</strong> شروع می‌شود. در این به‌روزرسانی، تغییر پردازش‌های کمکی همان پروفایل دیگر مهلت را از ابتدا شروع نمی‌کند. اگر این تغییر نزدیک پایان مهلت رخ دهد، ناظر پیش از توقف دست‌کم دو ثانیه برای بررسی پایداری پردازش‌ها صبر می‌کند.</p>

<p dir="rtl">بنر آغاز مهلت حدود <strong>۱۵ ثانیه</strong> نمایش داده می‌شود. اگر در تنظیمات دسترس‌پذیری ویندوز ۱۵ ثانیه یا بیشتر را انتخاب کرده باشید، خود ویندوز زمان نمایش را مدیریت می‌کند. با محو شدن بنر، اعلان تا پایان مهلت در مرکز اعلان‌های ویندوز می‌ماند. کلیک روی اعلان همان پروفایل را باز و توقف را لغو می‌کند. اگر اعلان را ببندید، مهلت ادامه پیدا می‌کند.</p>

<p dir="rtl"><strong>برای به‌روزرسانی</strong> اگر ناظر قبلی فعال است، توقف خودکار را خاموش کنید، پنل قبلی را ببندید و نصب‌کنندهٔ جدید را اجرا کنید. سپس توقف خودکار را از پنل جدید فعال کنید. پیش از توقف دستی، کارتان را ذخیره و نام پروفایل را بررسی کنید. توقف اجباری ممکن است کارهای ناتمام را قطع کند.</p>

| مهلت یک دقیقه‌ای | ادامهٔ کار در پس‌زمینه |
|---|---|
| ![نمونهٔ اعلان مهلت بازگشایی](docs/screenshots/notification-countdown-fa.png) | ![نمونهٔ هشدار کار فعال](docs/screenshots/notification-busy-fa.png) |

[نمای هشدار توقف دستی هنگام فعالیت](docs/screenshots/busy-warning-fa.png)

## Profile data and upgrades

Setup keeps existing registrations and the Auto-stop preference. Close the old dashboard before an upgrade. If a previous tray monitor is running, disable it first, then enable it again from the new dashboard. Replace old per-profile shortcuts through **Shortcuts**. Avoid running older Sync or Restore operations alongside this manager.

| Location | Contents |
|---|---|
| `%LOCALAPPDATA%\Programs\CodexProfileManager` | Installed program and bundled runtime |
| `%LOCALAPPDATA%\CodexProfileManager` | Registrations, isolated profiles, local monitor settings and optional individual shortcuts |
| `%USERPROFILE%\.codex` | Existing Windows profile |

To uninstall, disable the monitor, close the dashboard, unpin the links and remove only the **installed program** folder and its desktop and Start links. Keep both data locations if you want to retain your profiles. Removing a registration in the manager leaves its files on disk.

## More tools and source setup

<details>
<summary>Dashboard controls, console commands and memory estimates</summary>

The dashboard refreshes every 20 seconds while visible and idle. Filter by **All**, **Running** or **Background**. Use **…** for renaming, closing, removing a registration or trimming a working set. Hover over the RAM estimate for private memory. A missing desktop can still have independent workers. Refresh an unknown status before acting.

Select **Console tools**, then use a profile number to launch or focus a profile. The console also accepts the following keys.

| Keys | Actions |
|---|---|
| `M`, `S` | Manage registrations or regenerate per-profile shortcuts |
| `H`, `F`, `Q` | Help, refresh or quit |
| `B`, `W` | Trim a working set or open Memory Watch |
| `C`, `X`, `K` | Request close, request restart or stop a background profile after confirmation |

**Close** and **Restart** attempt a graceful close first. Check the target before confirming a forced exit. Memory estimates can count shared pages more than once. Trimming may briefly slow the program and memory usage can grow again.

Memory Watch samples about once per minute. A stable group with sustained growth of at least 128 MiB and 20% in private bytes over at least 10 minutes triggers a warning. Auto Boost is off by default. It requires two low-CPU background samples, at least 85% physical RAM usage and a desktop working set of at least 512 MiB. It trims at most one candidate per sample with a five-minute cooldown per profile. Memory Watch cannot terminate or restart processes.

</details>

<details>
<summary>Run from source, preview without accounts or build the installer</summary>

Source users need Python 3.13 or newer on PATH. Set `CPM_PYTHON` to a trusted full path to `python.exe` if necessary. There are no pip dependencies. Use Windows PowerShell 5.1 in a fresh checkout as a normal user.

```powershell
.\Open-Codex-Profiles.cmd
.\Open-Codex-Profiles.cmd /smart
.\Open-Codex-Profiles.cmd /console
```

For fictional profiles with all profile actions disabled, run `Preview-Interface.cmd` or `.\Desktop.ps1 -Preview -Locale fa`. Run `Test-Public.cmd` for the Python, launcher and WPF tests.

To build the offline installer on Windows x64, download the [official Python 3.13.17 Windows embeddable package (64-bit)](https://www.python.org/downloads/release/python-31317/). The builder verifies the archive digest, compiles the launchers with .NET Framework and checks the resulting ZIP.

```powershell
python.exe -I -B packaging\build.py --runtime python-3.13.17-embed-amd64.zip --output dist
```

</details>

## Privacy and limitations

The manager uses local process metadata and read-only task, queue and goal status checks. It does not collect telemetry, read message bodies or copy credentials. The optional monitor records a profile identifier, desktop identity and observation time for Smart selection. Notifications may show your profile label. Unsent drafts and some external work may be undetectable.

Isolated profiles use separate local folders with file-based credential storage. Other software running as the same Windows user can access those folders. Protect `auth.json` like a password and keep profile folders, logs and generated shortcuts private. Session expiry may require normal sign-in again. The launch mechanism depends on the official app's package layout and may change.

Use accounts you are authorized to access and follow the [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/). The project is independent and has no OpenAI endorsement. See [security](SECURITY.md), [test coverage](TEST-REPORT.md), [third-party notices](THIRD_PARTY_NOTICES.md), [contributing](CONTRIBUTING.md) and the [publication checklist](PUBLICATION-CHECKLIST.md). The project rights holders have not specified a software license.
