"""Small non-activating Win32 notices owned by the tray, never by the Codex MSIX."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass, replace
import math
import queue
import re
import time

# A shell balloon from a packaged process can activate the package's default app.
# Keep the launch target on the window itself. Never route by caption or last alert.
DELIVER = 0x8002
TICK = 0x113
PROFILE = re.compile(r'native|[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}')
ROOT = re.compile(r'[0-9a-f]{64}')
REOPEN = ('waiting', 'busy', 'unknown')


@dataclass(frozen=True)
class Notice:
    key: str
    root: str
    label: str
    event: str
    text: str
    fa: bool
    until: float

    def target(self, now):
        if self.event not in REOPEN or now >= self.until:
            return None
        if not PROFILE.fullmatch(self.key or '') or not ROOT.fullmatch(self.root or ''):
            return None
        return self.key, self.root


class Paint(c.Structure):
    _fields_ = [('dc', w.HDC), ('erase', w.BOOL), ('rect', w.RECT),
                ('restore', w.BOOL), ('update', w.BOOL), ('reserved', c.c_byte * 32)]


class Board:
    """Only the tray's message loop touches windows and GDI resources."""
    def __init__(self, user, instance, window_class, owner, activate):
        self.u, self.instance, self.window_class = user, instance, window_class
        self.owner, self.activate = owner, activate
        self.queue = queue.SimpleQueue()
        self.windows = {}
        self.pressed = None
        self.g = g = c.WinDLL('gdi32', use_last_error=True)
        handle, pointer = w.HANDLE, c.c_void_p

        def sig(fn, result, *args):
            fn.restype, fn.argtypes = result, args

        sig(user.SetTimer, c.c_size_t, handle, c.c_size_t, w.UINT, pointer)
        sig(user.KillTimer, w.BOOL, handle, c.c_size_t)
        sig(user.SystemParametersInfoW, w.BOOL, w.UINT, w.UINT, pointer, w.UINT)
        sig(user.SetWindowPos, w.BOOL, handle, handle, *([c.c_int] * 4), w.UINT)
        sig(user.InvalidateRect, w.BOOL, handle, pointer, w.BOOL)
        sig(user.BeginPaint, handle, handle, pointer)
        sig(user.EndPaint, w.BOOL, handle, pointer)
        sig(user.DrawTextW, c.c_int, handle, w.LPCWSTR, c.c_int, pointer, w.UINT)
        sig(user.FillRect, c.c_int, handle, pointer, handle)
        sig(user.SetWindowRgn, c.c_int, handle, handle, w.BOOL)
        sig(g.CreateRoundRectRgn, handle, *([c.c_int] * 6))
        sig(g.CreateSolidBrush, handle, w.DWORD)
        sig(g.SetTextColor, w.DWORD, handle, w.DWORD)
        sig(g.SetBkMode, c.c_int, handle, c.c_int)
        sig(g.SelectObject, handle, handle, handle)
        sig(g.DeleteObject, w.BOOL, handle)
        sig(g.CreateFontW, handle, *([c.c_int] * 5), *([w.DWORD] * 8), w.LPCWSTR)
        dpi = 96
        if hasattr(user, 'GetDpiForWindow'):
            sig(user.GetDpiForWindow, w.UINT, handle)
            dpi = user.GetDpiForWindow(owner) or 96
        self.scale = dpi / 96
        self.width, self.height = self.px(374), self.px(146)

    def px(self, value):
        return round(value * self.scale)

    def post(self, item):
        self.queue.put(item)
        self.u.PostMessageW(self.owner, DELIVER, 0, 0)

    def remove(self, hwnd):
        self.windows.pop(hwnd, None)
        if self.pressed and self.pressed[0] == hwnd:
            self.pressed = None
        self.u.DestroyWindow(hwnd)
        if not self.windows:
            self.u.KillTimer(self.owner, 1)

    def close(self):
        for hwnd in list(self.windows):
            self.remove(hwnd)

    def arrange(self):
        area = w.RECT()
        if not self.u.SystemParametersInfoW(48, 0, c.byref(area), 0):
            return
        y = area.bottom
        for hwnd in reversed(list(self.windows)):
            y -= self.height + self.px(10)
            if y < area.top:
                self.remove(hwnd)
                continue
            # HWND_TOPMOST, SWP_NOACTIVATE | SWP_SHOWWINDOW
            self.u.SetWindowPos(hwnd, -1, area.right - self.width - self.px(14), y,
                                self.width, self.height, 0x50)

    def deliver(self):
        while not self.queue.empty():
            item = self.queue.get_nowait()
            if isinstance(item, dict):
                # Newly visible, removed, replaced or no longer waiting.
                for hwnd, old in list(self.windows.items()):
                    if old.event not in REOPEN:
                        continue
                    root, deadline = item.get(old.key, ('', None))
                    if root != old.root or (old.event == 'waiting' and not deadline):
                        self.remove(hwnd)
                    elif old.event == 'waiting' and deadline != old.until:
                        self.windows[hwnd] = replace(old, until=deadline)
                continue
            for hwnd, old in list(self.windows.items()):
                if old.key == item.key:
                    self.remove(hwnd)
            if item.until <= time.monotonic():
                continue
            # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW, WS_POPUP
            hwnd = self.u.CreateWindowExW(0x08000080, self.window_class,
                    'Codex Profile Manager - ' + item.event, 0x80000000,
                    0, 0, self.width, self.height, self.owner, None, self.instance, None)
            if not hwnd:
                continue
            self.windows[hwnd] = item
            curve = self.px(24)
            region = self.g.CreateRoundRectRgn(0, 0, self.width+1, self.height+1, curve, curve)
            if region and not self.u.SetWindowRgn(hwnd, region, False):
                self.g.DeleteObject(region)
            self.u.SetTimer(self.owner, 1, 500, None)
        self.arrange()

    def tick(self):
        now = time.monotonic()
        changed = False
        for hwnd, item in list(self.windows.items()):
            if now >= item.until:
                self.remove(hwnd)
                changed = True
            elif item.event == 'waiting':
                self.u.InvalidateRect(hwnd, None, False)
        if changed:
            self.arrange()

    def paint(self, hwnd):
        item = self.windows[hwnd]
        ps = Paint()
        dc = self.u.BeginPaint(hwnd, c.byref(ps))
        if not dc:
            return
        def rect(x, y, right, bottom):
            return w.RECT(*(self.px(n) for n in (x, y, right, bottom)))

        def fill(box, color):
            brush = self.g.CreateSolidBrush(color)
            try:
                self.u.FillRect(dc, c.byref(box), brush)
            finally:
                self.g.DeleteObject(brush)

        def text(value, box, size, weight, color, flags):
            font = self.g.CreateFontW(-self.px(size), 0, 0, 0, weight, 0, 0, 0, 1,
                                      0, 0, 5, 0, 'Segoe UI')
            old = self.g.SelectObject(dc, font)
            try:
                self.g.SetTextColor(dc, color)
                self.u.DrawTextW(dc, value, -1, c.byref(box), flags | 0x800)  # DT_NOPREFIX
            finally:
                self.g.SelectObject(dc, old)
                self.g.DeleteObject(font)
        try:
            self.g.SetBkMode(dc, 1)
            fill(rect(0,0,374,146), 0x211B19)
            fill(rect(0,0,374,4), 0xFF7C95)
            align = 0x20002 if item.fa else 0
            text(item.label or 'Codex Profile Manager', rect(18,10,329,37), 17, 600, 0xFFFAFA, 0x8024 | align)
            text('×', rect(333,6,371,39), 22, 400, 0xD5CDCA, 0x25)
            text(item.text, rect(18,39,356,102), 14, 400, 0xE2DAD6, 0x10 | align)
            fill(rect(0,105,374,146), 0x47312E)
            if item.event in REOPEN:
                action = 'بازگشایی' if item.fa else 'Reopen'
                if item.event == 'waiting':
                    left = max(0, math.ceil(item.until-time.monotonic()))
                    action += f'   ·   {left} ثانیه' if item.fa else f'   ·   {left}s'
            else:
                action = 'مدیریت پروفایل‌ها' if item.fa else 'Open Profile Manager'
            text(action, rect(10,105,364,146), 15, 600, 0xFFDBCE, 0x25 | (align & 0x20000))
        finally:
            self.u.EndPaint(hwnd, c.byref(ps))

    def message(self, hwnd, msg, lp):
        if msg == 0x0F:
            self.paint(hwnd)
        elif msg == 0x21:
            return 3  # MA_NOACTIVATE
        elif msg == 0x10:
            self.remove(hwnd)
            self.arrange()
        elif msg in (0x201, 0x202):  # Require both button events on the same notice.
            dismiss = (lp & 0xffff) >= self.px(330) and (lp >> 16 & 0xffff) < self.px(42)
            if msg == 0x201:
                self.pressed = (hwnd, dismiss)
            else:
                pressed, self.pressed = self.pressed, None
                if pressed == (hwnd, dismiss):
                    item = self.windows[hwnd]
                    self.remove(hwnd)
                    self.arrange()
                    if not dismiss and time.monotonic() < item.until:
                        self.activate(item)
        else:
            return None
        return 0
