"""Native notification lifetimes and profile routing, owned by the tray thread."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass, replace
import math
import queue
import re
import secrets
import time
from xml.etree import ElementTree as ET

DELIVER = 0x8002
TICK = 0x113
MEDIUM_SECONDS = 15
SPI_GETMESSAGEDURATION = 0x2016
HISTORY_SECONDS = 60
PROFILE = re.compile(r'native|[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}')
ROOT = re.compile(r'[0-9a-f]{64}')
REOPEN = ('waiting', 'busy', 'unknown')


def _banner_cutoff(user, now):
    """Let Windows time the banner itself when its reading time is sufficient."""
    seconds = w.ULONG()
    try:
        get = user.SystemParametersInfoW
        get.argtypes = (w.UINT, w.UINT, w.LPVOID, w.UINT)
        get.restype = w.BOOL
        if get(SPI_GETMESSAGEDURATION, 0, c.byref(seconds), 0) and seconds.value >= MEDIUM_SECONDS:
            return None
    except (AttributeError, OSError):
        pass
    # WinRT has no medium duration. Use its long banner with a local cutoff
    # for short system defaults. Never change the user's global preference.
    return now + MEDIUM_SECONDS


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


@dataclass
class Entry:
    notice: Notice
    token: str
    hide_at: float | None

    @property
    def tag(self):
        return self.token[:16]

    def xml(self, silent):
        # The entire activation payload is an opaque single-use token. Profile
        # labels are plain text. No paths, profile IDs or commands in the XML.
        n = self.notice
        lang = 'fa-IR' if n.fa else 'en-US'
        toast = ET.Element('toast', launch=self.token)
        if not silent and self.hide_at is not None:
            toast.set('duration', 'long')
        binding = ET.SubElement(ET.SubElement(toast, 'visual'), 'binding', template='ToastGeneric')
        ET.SubElement(binding, 'text', lang=lang).text = n.label or 'Codex Profile Manager'
        ET.SubElement(binding, 'text', lang=lang).text = n.text
        if n.event in REOPEN:
            ET.SubElement(ET.SubElement(toast, 'actions'), 'action', arguments=self.token,
                          content='بازگشایی' if n.fa else 'Reopen', activationType='foreground')
        if silent:
            ET.SubElement(toast, 'audio', silent='true')
        return ET.tostring(toast, encoding='unicode')


class Board:
    """Keep live targets in memory only. WinRT callbacks post back to the tray."""
    def __init__(self, user, owner, activate, backend=None):
        self.u, self.owner, self.activate = user, owner, activate
        self.queue = queue.SimpleQueue()
        self.entries = {}
        self.backend = backend
        user.SetTimer.argtypes = (w.HANDLE, c.c_size_t, w.UINT, c.c_void_p)
        user.SetTimer.restype = c.c_size_t
        user.KillTimer.argtypes = (w.HANDLE, c.c_size_t)
        if self.backend is None:
            try:
                self._connect()
            except OSError:
                pass  # The notification platform can still be starting at sign-in.

    def _connect(self):
        from .toasts import WindowsToasts
        self.backend = WindowsToasts(self.post)

    def post(self, item):
        self.queue.put(item)
        self.u.PostMessageW(self.owner, DELIVER, 0, 0)

    def remove(self, key):
        entry = self.entries.pop(key, None)
        if entry:
            try:
                self.backend.remove(entry.tag)
            except OSError:
                pass  # The OS expiry still applies and the token has been revoked.
        return entry

    def close(self):
        self.u.KillTimer(self.owner, 1)
        for key in list(self.entries):
            self.remove(key)
        if self.backend:
            self.backend.close()
            self.backend = None

    def _show(self, notice):
        self.remove(notice.key)
        if time.monotonic() >= notice.until:
            return
        if self.backend is None:
            self._connect()
        now = time.monotonic()
        entry = Entry(notice, secrets.token_hex(16), _banner_cutoff(self.u, now))
        seconds = notice.until - now
        if seconds > 0:
            self.backend.show(entry.tag, entry.xml(False), seconds)
            self.entries[notice.key] = entry

    def _sync(self, background):
        for key, entry in list(self.entries.items()):
            old = entry.notice
            if old.event not in REOPEN and old.event != 'return':
                continue
            root, deadline = background.get(key, ('', None))
            if root != old.root or (old.event == 'waiting' and not deadline):
                self.remove(key)
            elif old.event == 'waiting' and deadline < old.until:
                entry.notice = replace(old, until=deadline)

    def deliver(self):
        while not self.queue.empty():
            item = self.queue.get_nowait()
            if isinstance(item, dict):
                self._sync(item)
            elif isinstance(item, str):
                for key, entry in list(self.entries.items()):
                    if item == entry.token:
                        self.remove(key)
                        if time.monotonic() < entry.notice.until:
                            self.activate(entry.notice)
                        break
            else:
                try:
                    self._show(item)
                except (OSError, ValueError):
                    # Notifications can be disabled or temporarily unavailable.
                    # Never fall back to the package's default activation.
                    continue
        self.tick()

    def tick(self):
        self.u.KillTimer(self.owner, 1)
        for key, entry in list(self.entries.items()):
            now = time.monotonic()
            if now >= entry.notice.until:
                self.remove(key)
            elif entry.hide_at is not None and now >= entry.hide_at:
                entry.hide_at = None
                try:
                    # Windows offers short/long, not arbitrary banner durations.
                    # Withdraw the long banner and keep one silent Center entry.
                    if self.backend.contains(entry.tag):
                        self.backend.remove(entry.tag)
                        remaining = entry.notice.until - time.monotonic()
                        if remaining > 0:
                            self.backend.show(entry.tag, entry.xml(True), remaining, silent=True)
                    else:
                        self.entries.pop(key, None)
                except OSError:
                    self.remove(key)
        if self.entries:
            due = min(min(e.hide_at or e.notice.until, e.notice.until) for e in self.entries.values())
            delay = max(1, math.ceil((due - time.monotonic()) * 1000))
            if not self.u.SetTimer(self.owner, 1, delay, None):
                for key in list(self.entries):
                    self.remove(key)
