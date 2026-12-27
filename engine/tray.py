"""Windows notification area icon. All windows and menu messages belong to this helper."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import threading
import os
import time

from .popups import Board, Notice, REOPEN, DELIVER, TICK

_MESSAGES = {
    'waiting': ('Auto-stop after 60 idle seconds. Click this notice to reopen this profile and cancel the timer.',
                'پس از ۶۰ ثانیه بی‌کاری متوقف می‌شود. برای بازگشایی همین پروفایل و لغو توقف، روی این پیام بزنید.'),
    'busy': ('A chat or task may still be running. Stop is paused. The 60-second timer restarts after work finishes.',
             'گفت‌وگو یا کاری در جریان است. توقف به تعویق افتاد. پس از پایان کار، مهلت یک دقیقه از نو شروع می‌شود.'),
    'unknown': ('Cannot verify activity. This profile will stay open until the idle check succeeds.',
                'وضعیت فعالیت مشخص نیست. تا وقتی بی‌کاری تأیید نشود پروفایل باز می‌ماند.'),
    'return': ('A stopped profile returned in the background. Checking again before stopping it.',
               'پروفایل متوقف‌شده در پس‌زمینه برگشته است. پیش از توقف دوباره بررسی می‌شود.'),
    'failed': ('Auto-stop could not finish safely. Open Profile Manager to check the status.',
               'توقف خودکار با اطمینان انجام نشد. وضعیت را در پنل بررسی کنید.'),
    'stopped': ('Background profile stopped. Confirm Open in Profile Manager to use it again.',
                'پروفایل پس‌زمینه متوقف شد. برای استفاده دوباره، بازگشایی آن را تأیید کنید.')
}

class Tray:
    def __init__(self):
        self.disable = threading.Event()
        self.ready = threading.Event()
        self.language='en'
        self.window=None
        self.board=None
        self.launches={}

    def __enter__(self):
        self.thread = threading.Thread(target=self._loop,daemon=True)
        self.thread.start()
        if not self.ready.wait(6) or not self.window:
            raise OSError('Could not create the Auto-stop tray icon.')
        return self

    def __exit__(self,*args):
        self.user.PostMessageW(self.window,0x10,0,0)
        self.thread.join(3)

    def notify(self, label, event, key='', root='', deadline=None):
        fa = self.language == 'fa'
        until = deadline if event == 'waiting' and deadline else time.monotonic() + 12
        self.board.post(Notice(key, root, label, event, _MESSAGES[event][int(fa)], fa, until))

    def opening(self, key):
        return self.launches.get(key, 0) > time.monotonic()

    def _start(self, script, *args):
        app = Path(__file__).resolve().parents[1] / script
        ps = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
        subprocess.Popen([str(ps), '-NoProfile', '-STA', '-WindowStyle', 'Hidden',
                          '-ExecutionPolicy', 'RemoteSigned', '-File', str(app), *args],
                         cwd=app.parent, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)

    def _activate(self, notice):
        if self.disable.is_set() or notice.until <= time.monotonic():
            return
        try:
            if notice.event not in REOPEN:
                self._start('Desktop.ps1', '-Locale', self.language)
                return
            target = notice.target(time.monotonic())
            if not target or self.opening(target[0]):
                return
            key, root = target
            # Cover the time before PowerShell can acquire the launch mutex.
            self.launches[key] = time.monotonic() + 12
            self._start('Codex-Profile-Manager.ps1', '-ProfileId', key, '-NoticeRoot', root)
        except OSError:
            self.notify(notice.label, 'failed', notice.key)

    def _icon(self):
        item=self.Icon()
        item.size=c.sizeof(item)
        item.hwnd=self.window
        item.id=1
        item.flags=7
        item.callback=0x8001
        item.icon=self.icon
        item.tip='Codex Profile Manager | Auto-stop 60s'
        return item

    def _loop(self):
        u=self.user=c.WinDLL('user32',use_last_error=True)
        k=c.WinDLL('kernel32',use_last_error=True)
        s=self.shell=c.WinDLL('shell32',use_last_error=True)
        handle=w.HANDLE
        callback=c.WINFUNCTYPE(c.c_ssize_t,w.HWND,w.UINT,w.WPARAM,w.LPARAM)
        class WindowClass(c.Structure):
            _fields_=[('style',w.UINT),('proc',callback),('extra',c.c_int),('winextra',c.c_int),
                      ('instance',handle),('icon',handle),('cursor',handle),('background',handle),
                      ('menu',w.LPCWSTR),('name',w.LPCWSTR)]
        class Icon(c.Structure):
            _fields_=[('size',w.DWORD),('hwnd',handle),('id',w.UINT),('flags',w.UINT),
                      ('callback',w.UINT),('icon',handle),('tip',c.c_wchar*128),
                      ('state',w.DWORD),('mask',w.DWORD),('info',c.c_wchar*256),('timeout',w.UINT),
                      ('title',c.c_wchar*64),('infoFlags',w.DWORD),('guid',c.c_byte*16),('balloon',handle)]
        self.Icon=Icon
        def signature(fn,result,*args):
            fn.restype=result
            fn.argtypes=args
        signature(k.GetModuleHandleW,handle,w.LPCWSTR)
        signature(u.RegisterClassW,w.ATOM,c.POINTER(WindowClass))
        signature(u.CreateWindowExW,handle,w.DWORD,w.LPCWSTR,w.LPCWSTR,w.DWORD,
                  c.c_int,c.c_int,c.c_int,c.c_int,handle,handle,handle,handle)
        signature(u.DefWindowProcW,c.c_ssize_t,handle,w.UINT,w.WPARAM,w.LPARAM)
        signature(u.PostMessageW,w.BOOL,handle,w.UINT,w.WPARAM,w.LPARAM)
        signature(u.LoadIconW,handle,handle,handle)
        signature(u.CreatePopupMenu,handle)
        signature(u.AppendMenuW,w.BOOL,handle,w.UINT,c.c_size_t,w.LPCWSTR)
        signature(u.TrackPopupMenu,w.UINT,handle,w.UINT,c.c_int,c.c_int,c.c_int,handle,handle)
        signature(u.SetForegroundWindow,w.BOOL,handle)
        signature(u.DestroyMenu,w.BOOL,handle)
        signature(u.DestroyWindow,w.BOOL,handle)
        signature(s.Shell_NotifyIconW,w.BOOL,w.DWORD,c.POINTER(Icon))
        instance=k.GetModuleHandleW(None)
        self.icon=u.LoadIconW(None,32516)
        restart=u.RegisterWindowMessageW('TaskbarCreated')
        def show_menu(hwnd):
            coord=w.POINT()
            u.GetCursorPos(c.byref(coord))
            menu=u.CreatePopupMenu()
            try:
                fa=self.language=='fa'
                u.AppendMenuW(menu,0,1,'مدیریت پروفایل‌ها' if fa else 'Open Profile Manager')
                u.AppendMenuW(menu,0,2,'خاموش کردن توقف خودکار و خروج' if fa else 'Turn off Auto-stop and exit')
                u.SetForegroundWindow(hwnd)
                choice=u.TrackPopupMenu(menu,0x102,coord.x,coord.y,0,hwnd,None)
            finally:
                u.DestroyMenu(menu)
            if choice==2:
                self.disable.set()
            elif choice==1:
                self._start('Desktop.ps1', '-Locale', self.language)

        @callback
        def proc(hwnd,msg,wp,lp):
            if hwnd != self.window:
                if self.board and hwnd in self.board.windows:
                    result = self.board.message(hwnd, msg, lp)
                    if result is not None:
                        return result
                return u.DefWindowProcW(hwnd,msg,wp,lp)
            if msg==DELIVER:
                self.board.deliver()
                return 0
            if msg==TICK:
                self.board.tick()
                return 0
            if msg==0x8001 and lp in (0x202,0x205):
                show_menu(hwnd)
                return 0
            if msg==restart and self.window:
                s.Shell_NotifyIconW(0,c.byref(self._icon()))
                return 0
            if msg==0x10:
                self.board.close()
                s.Shell_NotifyIconW(2,c.byref(self._icon()))
                u.DestroyWindow(hwnd)
                return 0
            if msg==2:
                u.PostQuitMessage(0)
                return 0
            return u.DefWindowProcW(hwnd,msg,wp,lp)
        cls=WindowClass()
        cls.proc,cls.instance,cls.name=proc,instance,'CodexProfileManagerAutoStop'
        signature(u.LoadCursorW, handle, handle, handle)
        cls.cursor = u.LoadCursorW(None, 32649)  # IDC_HAND
        if not u.RegisterClassW(c.byref(cls)):
            self.ready.set()
            return
        self.window=u.CreateWindowExW(0,cls.name,'Codex profile timer',0,0,0,0,0,None,None,instance,None)
        if self.window:
            self.board = Board(u, instance, cls.name, self.window, self._activate)
        if not self.window or not s.Shell_NotifyIconW(0,c.byref(self._icon())):
            self.window=None
            self.ready.set()
            return
        self.ready.set()
        msg=w.MSG()
        while u.GetMessageW(c.byref(msg),None,0,0)>0:
            u.TranslateMessage(c.byref(msg))
            u.DispatchMessageW(c.byref(msg))
