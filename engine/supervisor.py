"""Session-local watcher. No startup task, remote service, login or message access."""
from __future__ import annotations

from contextlib import contextmanager
import ctypes
from ctypes import wintypes as wt
from dataclasses import dataclass
import os
from pathlib import Path
import time

from . import activity, memory, policy, registry, stop
from .common import SafeError, atomic_write, json_bytes, profiles_from_registry, safe

GRACE = 60
REAPPEARED = 10
SCAN = 7
SETTLE = 2


@dataclass
class Observation:
    root: str
    event: float
    seen: float
    identity: str
    cpu: float
    deadline: float | None = None
    warned: str = ''
    visible: bool = False


class Timers:
    """Track only desktops seen open and then hidden, or a remembered stop."""
    def __init__(self):
        self.items = {}

    def observe(self, row, event, state, now):
        key, root = row['id'], row['root_identity']
        locked = event.get('stopped', False)
        stamp = event.get('at', 0)
        if row['roots'] != 1 or not root:
            self.items.pop(key, None)
            return None, ''
        old = self.items.get(key)
        if row['partial'] or row['state'] not in ('running','background'):
            # Keep previous evidence of a window for this exact desktop only.
            # The next complete observation must start a fresh grace period.
            if old and old.root == root and old.event == stamp:
                old.deadline = None
            else:
                self.items.pop(key, None)
            return None, ''
        new = (not old or old.root != root or old.event != stamp)
        if new:
            old = self.items[key] = Observation(root,stamp,now,row['identity'],row['cpu'])
        gap = now - old.seen
        high_cpu = (not new and row['identity']==old.identity and gap>0
                    and row['cpu'] - old.cpu > gap*.25)
        changed = old.identity != row['identity']
        old.seen, old.identity, old.cpu = now, row['identity'], row['cpu']
        if row['state']=='running':
            old.deadline, old.visible, old.warned = None, True, ''
            return None, ''
        if not (old.visible or locked):
            return None, ''  # Unknown background processes at startup are left alone.
        reset = old.deadline is not None
        if gap>2*SCAN+4:
            old.deadline = None
        if state!='idle' or high_cpu:
            old.deadline = None
            reason = state if state!='idle' else 'busy'
            message = reason if old.warned!=reason else ''
            old.warned = reason
            return None, message
        if old.deadline is None:
            duration = REAPPEARED if locked and not old.visible and not old.warned else GRACE
            old.deadline = now + duration
            old.warned = ''
            return duration, '' if reset else ('return' if duration==REAPPEARED else 'waiting')
        # A renderer or helper can exit normally after the last window closes.
        # The grace belongs to this desktop instance, not its temporary children.
        # A changed group still needs a second complete, idle sample with the
        # same members before stop_if_idle can pin and revalidate that group.
        if changed:
            old.deadline = max(old.deadline, now + SETTLE)
        return max(0,old.deadline-now), ''


@contextmanager
def mutex(name):
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateMutexW.argtypes = (wt.LPVOID, wt.BOOL, wt.LPCWSTR)
    k.CreateMutexW.restype = wt.HANDLE
    k.WaitForSingleObject.argtypes = (wt.HANDLE, wt.DWORD)
    k.ReleaseMutex.argtypes = k.CloseHandle.argtypes = (wt.HANDLE,)
    h = k.CreateMutexW(None,False,'Local\\CodexProfileManager.'+name)
    if not h:
        raise OSError('Cannot acquire profile lock')
    acquired = k.WaitForSingleObject(h,0) in (0,128)
    try:
        yield acquired
    finally:
        if acquired:
            k.ReleaseMutex(h)
        k.CloseHandle(h)


def interactive_desktop():
    """Do not treat a locked workstation or a secure desktop as an empty screen."""
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.OpenInputDesktop.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
    user.OpenInputDesktop.restype = wt.HANDLE
    user.CloseDesktop.argtypes = (wt.HANDLE,)
    user.GetUserObjectInformationW.argtypes = (wt.HANDLE, ctypes.c_int, wt.LPVOID, wt.DWORD, ctypes.POINTER(wt.DWORD))
    handle = user.OpenInputDesktop(0,False,1)  # DESKTOP_READOBJECTS
    if not handle:
        return False
    try:
        name, size = ctypes.create_unicode_buffer(256), wt.DWORD()
        return bool(user.GetUserObjectInformationW(handle,2,name,ctypes.sizeof(name),ctypes.byref(size))
                    and name.value.casefold()=='default')
    finally:
        user.CloseDesktop(handle)


def stop_if_idle(root, native, key, expected, settings, allowed=interactive_desktop):
    # Same lock order as Open, shortcuts and manual Stop. The generation,
    # open time and group identity bind the decision to one observation.
    with mutex('Launch.' + key.lower()) as locked:
        if not locked:
            raise SafeError('Launch pending.')
        with registry.manager_lock(safe(root,'v4')):
            fresh = policy.load(root)
            if (not fresh['enabled'] or fresh['generation'] != settings['generation']
                    or fresh['profiles'].get(key) != settings['profiles'].get(key)):
                raise SafeError('Auto-stop settings changed.')
            registry.legacy_guard(root,key)
            profiles = profiles_from_registry(root,native)
            target = next((p for p in profiles if p.id==key), None)
            if target is None:
                raise SafeError('Profile changed.')

            def verify():
                if activity.check(target) != 'idle' or not allowed():
                    raise SafeError('Activity detected or uncertain.')
            verify()
            stop.background(profiles,key,expected,before_exit=verify)
            policy.record(root,key,True,'automatic')


class Monitor:
    def __init__(self,root,native,notify,allowed=interactive_desktop,opening=lambda key:False):
        self.root, self.native, self.notify = root,native,notify
        self.allowed = allowed
        self.opening = opening
        self.background = {}
        self.timers = Timers()
        self.generation = None
        self.visibility = {}
        self.focus_roots = {}
        self.focus = None
        self.last_error = set()

    def scan(self, settings, now=None):
        if self.generation != settings['generation']:
            self.timers = Timers()
            self.focus = None
            self.generation = settings['generation']
        profiles = profiles_from_registry(self.root,self.native)
        _,groups,data = memory._collect(profiles)
        current = time.monotonic() if now is None else now
        self.visibility.clear()
        self.focus_roots.clear()
        self.background = {}
        waiting = {}
        for profile,row in zip(profiles,data['profiles']):
            key = profile.id
            label = registry.public_caption(profile.name)
            event = settings['profiles'].get(key,{})
            members = {m.pid for m in groups[key]}
            if members and row['state'] in ('running','background'):
                self.visibility[key] = (members, row['state']=='running')
            if row['state']=='running' and not row['partial'] and row['roots']==1:
                for member in groups[key]:
                    if getattr(member,'trimmable',False):
                        self.focus_roots[member.pid] = (key,row['root_identity'])
                if row.get('window_rank') == -1:
                    self.focus = {'id':key, 'root':row['root_identity'], 'at':time.time()}
            state = activity.check(profile) if row['state']=='background' else 'unknown'
            remaining,notice = self.timers.observe(row,event,state,current)
            observation = self.timers.items.get(key)
            if observation and row['state']=='background' and not row['partial']:
                self.background[key] = (observation.root, observation.deadline)
            if notice:
                self.notify(label, notice, key, row['root_identity'], self.timers.items[key].deadline)
            if remaining is None:
                continue
            if remaining > 0:
                waiting[key] = {'root':row['root_identity'],'deadline':time.time()+remaining}
                continue
            if self.opening(key):
                self.timers.items[key].deadline = None
                continue
            try:
                stop_if_idle(self.root,self.native,key,row['identity'],settings,
                             lambda: self.allowed() and not self.opening(key))
                self.timers.items.pop(key,None)
                self.last_error.discard(key)
                self.background.pop(key, None)  # Successful auto-stop is silent.
            except (OSError,ValueError,TypeError,SafeError):
                self.timers.items[key].deadline = None
                if key not in self.last_error:
                    self.notify(label,'failed',key)
                    self.last_error.add(key)
        return waiting

    def changed(self):
        # Cheap window-only polling avoids launching a CIM query every second.
        order = memory._visible_order()
        visible = set(order)
        # Remember only a registered foreground desktop, never window titles
        # or activity in other apps. Persist with the next normal status update.
        foreground = next((pid for pid, rank in order.items() if rank == -1), None)
        if foreground in self.focus_roots:
            key, root = self.focus_roots[foreground]
            self.focus = {'id':key, 'root':root, 'at':time.time()}
        changed = False
        for key,(members,was_visible) in self.visibility.items():
            present = bool(visible & members)
            if present != was_visible:
                changed = True
                if present:
                    self.timers.items.pop(key,None)
        return changed


def watch(root,native,tray):
    def allowed():
        return not tray.disable.is_set() and tray.thread.is_alive() and interactive_desktop()
    monitor = Monitor(root,native,tray.notify,allowed,tray.opening)
    status = safe(root,'v4/auto-status.json')
    next_scan = 0
    generation = None
    error = False
    last_actions = {}
    while tray.thread.is_alive():
        try:
            settings = policy.load(root)
            if not settings['enabled']:
                break
            tray.language=settings['language']
            if tray.disable.is_set():
                with registry.manager_lock(safe(root,'v4')):
                    policy.configure(root,False,tray.language)
                break
            if not interactive_desktop():
                tray.board.post({})
                for item in monitor.timers.items.values():
                    item.deadline = None
                next_scan = 0
                time.sleep(2)
                continue
            if (time.monotonic()>=next_scan or generation!=settings['generation']
                    or last_actions!=settings['profiles'] or monitor.changed()):
                generation=settings['generation']
                last_actions=settings['profiles']
                waiting=monitor.scan(settings)
                tray.board.post(monitor.background)
                tick=time.time()
                atomic_write(status,json_bytes({'at':tick,'waiting':waiting,'focus':monitor.focus}))
                delay = min([SCAN if waiting or any(not v for _,v in monitor.visibility.values()) else 15]
                            + [max(1,v['deadline']-tick) for v in waiting.values()])
                if any(not event['stopped'] and key not in monitor.visibility and 0<=tick-event['at']<12
                       for key,event in last_actions.items()):
                    delay = 1
                next_scan=time.monotonic()+delay
                error=False
        except (SafeError,OSError,ValueError,TypeError,KeyError):
            for item in monitor.timers.items.values():
                item.deadline = None
            if not error:
                tray.notify('', 'failed')
                error=True
            next_scan=0
            time.sleep(3)
        time.sleep(1)
    atomic_write(status,json_bytes({}))


def main():
    if os.name!='nt' or ctypes.WinDLL('shell32').IsUserAnAdmin():
        return 1
    root = Path(os.environ['LOCALAPPDATA'])/'CodexProfileManager'
    native = Path.home()/'.codex'
    with mutex('AutoStop') as owner:
        if not owner or not policy.load(root)['enabled']:
            return 0
        from .tray import Tray
        with Tray() as tray:
            watch(root,native,tray)
    return 0
