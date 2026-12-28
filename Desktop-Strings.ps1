# Keep UTF-8 BOM for Windows PowerShell 5.1.
$script:English = @{
    AutoOn='Auto-stop  60s'; AutoOff='Auto-stop off'; EnableAuto='Enable auto-stop?'; DisableAuto='Turn off auto-stop?'
    AutoPending='Waiting for monitor'
    Enable='Enable'; Disable='Turn off'; Starting='Waiting for the monitor. The dashboard will retry automatically.'
    EnableAutoBody='A tray monitor will stay active after the dashboard closes. When the last window closes, it waits 60 idle seconds, then forcibly stops the profile. It checks local task and queue status. Active or unverified tasks delay the stop. Save unfinished work first.'
    DisableAutoBody='This cancels all timers and exits the tray monitor. Stopped profiles still ask for confirmation before opening.'
    AutoEnabled='Auto-stop enabled. Close the last window to start the timer.'; AutoDisabled='Auto-stop is off.'
    Busy='Task in progress'; Unverified='Activity unknown'; Held='Stopped by manager'; Countdown='Stop in ~{0}s'
    BusyWarning='A chat or task is active or queued. Stop will interrupt it. Cancel to let it finish.'
    UnknownWarning='Activity could not be verified. A chat may still be running.'; Force='Stop anyway'
    Language='فارسی'; Help='Help'; Preview='Preview'
    SystemLabel='System memory'; Available='{0} available'; CodexLabel='Codex RAM'
    BackgroundLabel='Background'; ActiveCount='{0} active profiles'; ActiveOne='1 active profile'
    BackgroundCount='{0} profiles'; BackgroundOne='1 profile'
    ProfileLabel='Profiles'; All='All'; Running='Running'; Background='Background'
    Add='Add profile'; Shortcuts='Shortcuts'; Tools='Console tools'; Refresh='Refresh (F5)'
    Native='Windows profile'; Isolated='Isolated profile'; Absent='No desktop'; Unknown='Unknown'
    SmartHint='ChatGPT Smart currently opens this profile.'
    SmartLinks='Create Smart shortcut'; Individual='Create separate shortcuts for all profiles'
    SmartReady='ChatGPT Smart is on your desktop and in Start. Right-click it to pin it to the taskbar.'
    ShortcutsBody='Current choice: {0}

Smart focuses the most recent window or reopens a background profile. When all profiles are stopped, it opens the last one stopped. Your sign-ins stay separate.

Use the Smart shortcut on your desktop or in Start. To pin it, right-click the shortcut and choose Pin to taskbar.'
    Open='Open'; Focus='Focus'; Reopen='Reopen'; Stop='Stop'; More='Profile actions'
    Processes='{0} processes'; SingleProcess='1 process'; Private='Private memory  {0}'
    Empty='No matching profiles'; First='Add a profile to get started.'
    Updated='Updated {0}'; Loading='Checking profiles…'; Working='Working…'
    Partial='* Partial memory estimate'; UpdateFailed='Status unavailable. Press F5 to retry.'
    StopTitle='Stop {0}?'; StopConfirm='Stop profile'
    StopBody='This will force {0} verified Codex processes for this background profile to exit. Unfinished work could be lost. Other profiles and independent tools will stay open. You can reopen this profile later.'
    Stopped='Stopped the profile. Confirmed exit of {0} processes.'
    Cancel='Cancel'; Done='Done'; Okay='OK'; Label='Profile label'
    Rename='Rename'; RenameBody='Enter a new label for this profile.'
    Remove='Remove registration'; RemoveBody='This removes the registration and its local shortcut. The profile files and sign-in data will stay on this computer.'
    Trim='Trim memory'; TrimBody='Release unused working-set pages for this desktop. Memory use can grow again, and the app may slow down briefly.'
    Close='Close window'; CloseBody='Save your work first. Codex may keep running in the background. Use Stop after closing the window to end its verified processes.'
    AddBody='Enter a label for your new isolated profile. Codex will store its sign-in tokens in a local file. Keep that file private. Sign in through Codex after opening this profile.'
    Create='Create profile'; Saved='Saved'; Added='Profile created. Open it to sign in.'; Removed='Registration removed. Profile data retained.'
    Renamed='Profile renamed.'; Trimmed='Trimmed {0} desktop processes.'; LinksCreated='Created {0} profile shortcuts.'
    CloseRequested='Close requested. Check the current status before using Stop.'
    Demo='Preview uses sample data. No changes were made.'
    HelpBody='Running means a window is visible. Background means the desktop is still active without a visible window. No desktop means no matching main process was found. Independent workers can remain.

RAM is an estimate. An asterisk marks partial results. Hover over the RAM value to see private memory. Status refreshes every 20 seconds.

Stop is available only for one verified background desktop. Save unfinished work first. Console tools includes Memory Watch and Restart.'
}
$script:Persian = @{
    AutoOn='توقف خودکار ۶۰ ثانیه'; AutoOff='توقف خودکار خاموش'; EnableAuto='توقف خودکار فعال شود؟'; DisableAuto='توقف خودکار خاموش شود؟'
    AutoPending='در انتظار ناظر'
    Enable='فعال‌سازی'; Disable='خاموش کردن'; Starting='در انتظار اجرای ناظر. پنل به‌طور خودکار دوباره تلاش می‌کند.'
    EnableAutoBody='ناظر کنار ساعت ویندوز پس از بستن پنل هم فعال می‌ماند. با بستن آخرین پنجره و گذشت یک دقیقه بی‌کاری، پردازش‌های پروفایل به‌اجبار بسته می‌شوند. ناظر وضعیت کارها و صف محلی را بررسی می‌کند. اگر کاری فعال باشد یا وضعیت مشخص نباشد، توقف به تعویق می‌افتد. ابتدا کارتان را ذخیره کنید.'
    DisableAutoBody='تمام زمان‌سنج‌ها لغو می‌شوند و ناظر بسته می‌شود. باز کردن پروفایل متوقف‌شده همچنان به تأیید شما نیاز دارد.'
    AutoEnabled='توقف خودکار فعال شد. مهلت یک دقیقه با بستن آخرین پنجره شروع می‌شود.'; AutoDisabled='توقف خودکار خاموش شد.'
    Busy='کار در جریان است'; Unverified='فعالیت نامشخص'; Held='متوقف‌شده'; Countdown='حدود {0} ثانیه تا توقف'
    BusyWarning='گفت‌وگو یا کاری در جریان یا در صف است. برای جلوگیری از قطع آن، انصراف را انتخاب کنید.'
    UnknownWarning='وضعیت فعالیت مشخص نیست. ممکن است گفت‌وگویی در جریان باشد.'; Force='با این حال متوقف کن'
    Language='English'; Help='راهنما'; Preview='پیش‌نمایش'
    SystemLabel='حافظهٔ سیستم'; Available='{0} آزاد'; CodexLabel='رم کدکس'
    BackgroundLabel='رم پس‌زمینه'; ActiveCount='{0} پروفایل فعال'; ActiveOne='۱ پروفایل فعال'
    BackgroundCount='{0} پروفایل'; BackgroundOne='۱ پروفایل'
    ProfileLabel='پروفایل‌ها'; All='همه'; Running='در حال اجرا'; Background='پس‌زمینه'
    Add='پروفایل جدید'; Shortcuts='ساخت میان‌برها'; Tools='ابزارهای کنسول'; Refresh='به‌روزرسانی (F5)'
    Native='پروفایل ویندوز'; Isolated='پروفایل مجزا'; Absent='دسکتاپ بسته'; Unknown='نامشخص'
    SmartHint='میان‌بر ChatGPT Smart در حال حاضر این پروفایل را باز می‌کند.'
    SmartLinks='ساخت میان‌بر هوشمند'; Individual='ساخت میان‌بر جداگانه برای هر پروفایل'
    SmartReady='میان‌بر هوشمند در دسکتاپ و منوی Start ساخته شد. برای پین کردن روی آن راست‌کلیک کنید.'
    ShortcutsBody='انتخاب فعلی «{0}» است.

میان‌بر هوشمند آخرین پنجره یا پروفایل پس‌زمینه را باز می‌کند. اگر همه متوقف باشند، آخرین پروفایلی که متوقف شده باز می‌شود. اطلاعات ورود هر حساب جدا می‌ماند.

این میان‌بر در دسکتاپ و منوی Start قرار می‌گیرد. برای افزودن به نوار وظیفه روی آن راست‌کلیک کنید و Pin to taskbar را بزنید.'
    Open='باز کردن'; Focus='نمایش'; Reopen='بازگشایی'; Stop='توقف'; More='گزینه‌های پروفایل'
    Processes='{0} پردازش'; SingleProcess='۱ پردازش'; Private='حافظهٔ اختصاصی  {0}'
    Empty='پروفایلی با این وضعیت پیدا نشد.'; First='برای شروع یک پروفایل بسازید.'
    Updated='آخرین بررسی {0}'; Loading='در حال بررسی پروفایل‌ها…'; Working='در حال انجام…'
    Partial='* برآورد حافظه ناقص است'; UpdateFailed='وضعیت در دسترس نیست. برای تلاش دوباره F5 را بزنید.'
    StopTitle='توقف «{0}»؟'; StopConfirm='توقف پروفایل'
    StopBody='با تأیید شما {0} پردازش تأییدشدهٔ کدکس برای این پروفایل به‌اجبار بسته می‌شوند. ممکن است کارهای ناتمام از دست بروند. پروفایل‌های دیگر و ابزارهای مستقل باز می‌مانند. بعداً می‌توانید این پروفایل را دوباره باز کنید.'
    Stopped='پروفایل متوقف شد. خروج {0} پردازش تأیید شد.'
    Cancel='انصراف'; Done='بستن'; Okay='باشه'; Label='نام پروفایل'
    Rename='تغییر نام'; RenameBody='نام جدید پروفایل را وارد کنید.'
    Remove='حذف از فهرست'; RemoveBody='فقط نام پروفایل از فهرست و میان‌بر محلی آن حذف می‌شوند. فایل‌ها و اطلاعات ورود روی رایانه باقی می‌مانند.'
    Trim='کاهش مصرف رم'; TrimBody='بخشی از حافظهٔ این پروفایل آزاد می‌شود. ممکن است برنامه موقتاً کند شود و مصرف حافظه دوباره افزایش یابد.'
    Close='بستن پنجره'; CloseBody='ابتدا کارهایتان را ذخیره کنید. اگر کدکس بعد از بستن پنجره در پس‌زمینه فعال ماند، برای پایان دادن به پردازش‌هایش «توقف» را بزنید.'
    AddBody='نامی برای پروفایل جدید وارد کنید. کدکس اطلاعات ورود را در یک فایل محلی ذخیره می‌کند. این فایل را خصوصی نگه دارید. پس از باز کردن پروفایل در خود کدکس وارد حساب شوید.'
    Create='ساخت پروفایل'; Saved='ذخیره شد'; Added='پروفایل ساخته شد. برای ورود به حساب آن را باز کنید.'; Removed='پروفایل از فهرست حذف شد. فایل‌ها محفوظ ماندند.'
    Renamed='نام پروفایل تغییر کرد.'; Trimmed='مصرف حافظهٔ {0} پردازش دسکتاپ بهینه شد.'; LinksCreated='{0} میان‌بر برای پروفایل‌ها ساخته شد.'
    CloseRequested='درخواست بستن پنجره ارسال شد. پیش از توقف، وضعیت را بررسی کنید.'
    Demo='این پیش‌نمایش از داده‌های نمونه استفاده می‌کند. تغییری انجام نشد.'
    HelpBody='«در حال اجرا» یعنی پنجره باز است. «پس‌زمینه» یعنی پنجره بسته است ولی پردازش دسکتاپ هنوز فعال است. «دسکتاپ بسته» یعنی پردازش اصلی پیدا نشد. ممکن است ابزارهای مستقل فعال باشند.

مصرف رم تقریبی است. ستاره یعنی اندازه‌گیری ناقص بوده است. برای دیدن حافظهٔ اختصاصی نشانگر را روی عدد رم ببرید. وضعیت هر ۲۰ ثانیه به‌روز می‌شود.

توقف فقط برای پروفایل پس‌زمینه با یک پردازش اصلی تأییدشده فعال است. ابتدا کارتان را ذخیره کنید. پایش حافظه و راه‌اندازی مجدد در بخش ابزارهای کنسول در دسترس‌اند.'
}
