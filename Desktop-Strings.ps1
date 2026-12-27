# Keep UTF-8 BOM for Windows PowerShell 5.1.
$script:English = @{
    Language='فارسی'; Help='Help'; Preview='Preview'
    SystemLabel='System memory'; Available='{0} available'; CodexLabel='Codex RAM'
    BackgroundLabel='Background'; ActiveCount='{0} active profiles'; ActiveOne='1 active profile'
    BackgroundCount='{0} profiles'; BackgroundOne='1 profile'
    ProfileLabel='Profiles'; All='All'; Running='Running'; Background='Background'
    Add='Add profile'; Shortcuts='Shortcuts'; Tools='Console tools'; Refresh='Refresh (F5)'
    Native='Default profile'; Isolated='Isolated profile'; Absent='No desktop'; Unknown='Unknown'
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
    Renamed='Profile renamed.'; Trimmed='Trimmed {0} desktop processes.'; LinksCreated='Created {0} shortcuts in the launcher folder.'
    CloseRequested='Close requested. Check the current status before using Stop.'
    Demo='Preview uses sample data. No changes were made.'
    HelpBody='Running means a window is visible. Background means the desktop is still active without a visible window. No desktop means no matching main process was found. Independent workers can remain.

RAM is an estimate. An asterisk marks partial results. Hover over the RAM value to see private memory. Status refreshes every 20 seconds.

Stop is available only for one verified background desktop. Save unfinished work first. Console tools includes Memory Watch and Restart.'
}
$script:Persian = @{
    Language='English'; Help='راهنما'; Preview='پیش‌نمایش'
    SystemLabel='حافظهٔ سیستم'; Available='{0} آزاد'; CodexLabel='رم کدکس'
    BackgroundLabel='رم پس‌زمینه'; ActiveCount='{0} پروفایل فعال'; ActiveOne='۱ پروفایل فعال'
    BackgroundCount='{0} پروفایل'; BackgroundOne='۱ پروفایل'
    ProfileLabel='پروفایل‌ها'; All='همه'; Running='در حال اجرا'; Background='پس‌زمینه'
    Add='پروفایل جدید'; Shortcuts='ساخت میان‌برها'; Tools='ابزارهای کنسول'; Refresh='به‌روزرسانی (F5)'
    Native='پروفایل پیش‌فرض'; Isolated='پروفایل مجزا'; Absent='دسکتاپ بسته'; Unknown='نامشخص'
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
    Renamed='نام پروفایل تغییر کرد.'; Trimmed='مصرف حافظهٔ {0} پردازش دسکتاپ بهینه شد.'; LinksCreated='{0} میان‌بر در پوشهٔ برنامه ساخته شد.'
    CloseRequested='درخواست بستن پنجره ارسال شد. پیش از توقف، وضعیت را بررسی کنید.'
    Demo='این پیش‌نمایش از داده‌های نمونه استفاده می‌کند. تغییری انجام نشد.'
    HelpBody='«در حال اجرا» یعنی پنجره باز است. «پس‌زمینه» یعنی پنجره بسته است ولی پردازش دسکتاپ هنوز فعال است. «دسکتاپ بسته» یعنی پردازش اصلی پیدا نشد. ممکن است ابزارهای مستقل فعال باشند.

مصرف رم تقریبی است. ستاره یعنی اندازه‌گیری ناقص بوده است. برای دیدن حافظهٔ اختصاصی نشانگر را روی عدد رم ببرید. وضعیت هر ۲۰ ثانیه به‌روز می‌شود.

توقف فقط برای پروفایل پس‌زمینه با یک پردازش اصلی تأییدشده فعال است. ابتدا کارتان را ذخیره کنید. پایش حافظه و راه‌اندازی مجدد در بخش ابزارهای کنسول در دسترس‌اند.'
}
