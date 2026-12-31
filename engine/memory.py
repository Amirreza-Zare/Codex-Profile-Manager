"""Local, opt-in memory tools. Never terminate processes or modify Codex data.

Only verified, same-user/session desktops, their known descendants and
profile-specific detached crash reporters are attributed. Trimming is restricted to the desktop executable (including its
renderers), not app servers, tools, unrelated applications or system caches.
"""
from __future__ import annotations

from collections import defaultdict, deque
import ctypes
from ctypes import wintypes as wt
import hashlib
import ntpath
import os
import subprocess
import time
from typing import NamedTuple

from . import windows
from .common import SafeError

MIB = 1024 * 1024
PRESSURE = 85
MIN_TRIM = 512 * MIB
COOLDOWN = 300
INTERVAL = 60
LEAK_SPAN = 600


class Member(NamedTuple):
    pid: int
    creation: int
    root: bool
    trimmable: bool
    image: str
    detached: bool = False


def _path(value):
    return ntpath.normcase(ntpath.normpath(str(value))) if value and ntpath.isabs(str(value)) else None


def assign_members(profiles, rows):
    """Rows are already owner/session verified and contain parsed argv.
    Attribution is strict: a managed root owns itself; only known descendants
    whose creation follows the parent and whose flags do not conflict inherit.
    """
    native = next((p.id for p in profiles if p.mode.lower() == 'native'), None)
    dirs = {_path(p.user_data): p.id for p in profiles if p.user_data is not None}
    groups = {p.id: [] for p in profiles}
    nodes = {r['pid']: r for r in rows if r.get('creation') and r.get('argv') and r.get('image')}
    assigned = {}
    roots = set()
    root_images = {}
    for r in nodes.values():
        if r['name'].lower() != 'chatgpt.exe' or not windows._DESKTOP_PATH.search(r['image']):
            continue
        if windows._switches(r['argv'], '--type'):
            continue
        roots.add(r['pid'])  # Unrecognized desktop roots must never inherit another owner.
        values = windows._switches(r['argv'], '--user-data-dir')
        key = native if not values else dirs.get(_path(values[0])) if len(values) == 1 else None
        if key is not None:
            assigned[r['pid']] = key
            root_images[r['pid']] = _path(r['image'])
            groups[key].append(Member(r['pid'], r['creation'], True, True, r['image']))
    # Iterate until no further verified descendants can be attributed.
    while True:
        changed = False
        for r in nodes.values():
            pid, parent = r['pid'], r['parent']
            if pid in assigned or pid in roots or parent not in assigned or parent not in nodes:
                continue
            if nodes[parent]['creation'] > r['creation']:
                continue
            key = assigned[parent]
            name = r['name'].lower()
            same_app = name == 'chatgpt.exe' and _path(r['image']) == root_images[parent]
            if not same_app:
                if name not in windows._CODEX_NAMES:
                    continue
                # Only count known worker binaries in the same packaged app directory.
                appdir=ntpath.dirname(root_images[parent])
                try:
                    if ntpath.commonpath([appdir,_path(r['image']) or '']) != appdir:
                        continue
                except ValueError:
                    continue
            if same_app and not windows._switches(r['argv'], '--type'):
                continue
            flags = windows._switches(r['argv'], '--user-data-dir')
            if flags:
                flag_owner = dirs.get(_path(flags[0])) if len(flags) == 1 else 'ambiguous'
                if flag_owner != key and not (same_app and key == native and flag_owner is None):
                    continue
            # A Codex CLI/app server below the desktop is measured, not trimmed.
            assigned[pid] = key
            root_images[pid] = root_images[parent]
            groups[key].append(Member(pid, r['creation'], False, same_app, r['image']))
            changed = True
        if not changed:
            break
    # A previous desktop can leave its Crashpad handler behind. Only include
    # an independently verified orphan with BOTH explicit profile paths.
    # Do this last so its descendants never inherit this special attribution.
    for pid, row in nodes.items():
        if not row.get('detached') or pid in assigned or row['parent'] in nodes:
            continue
        args = row['argv']
        data = windows._switches(args, '--user-data-dir')
        db = windows._switches(args, '--database')
        if (row['name'].lower() != 'chatgpt.exe' or not windows._DESKTOP_PATH.search(row['image'])
                or windows._switches(args, '--type') != ['crashpad-handler']
                or len(data)!=1 or len(db)!=1 or not _path(data[0])):
            continue
        key = dirs.get(_path(data[0]))
        if (key is None or key == native
                or _path(db[0]) != ntpath.join(_path(data[0]), 'crashpad')):
            continue
        groups[key].append(Member(pid, row['creation'], False, False, row['image'], True))
    return groups


class _Counters(ctypes.Structure):
    _fields_ = [('cb', wt.DWORD), ('PageFaultCount', wt.DWORD)] + [
        (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
        'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
        'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]


class _CountersEx2(_Counters):
    _fields_ = [('PrivateWorkingSetSize', ctypes.c_size_t),
                ('SharedCommitUsage', ctypes.c_ulonglong)]


class _MemoryStatus(ctypes.Structure):
    _fields_ = [('dwLength', wt.DWORD), ('dwMemoryLoad', wt.DWORD)] + [
        (name, ctypes.c_ulonglong) for name in ('ullTotalPhys','ullAvailPhys','ullTotalPageFile',
        'ullAvailPageFile','ullTotalVirtual','ullAvailVirtual','ullAvailExtendedVirtual')]


class _PerformanceInfo(ctypes.Structure):
    _fields_ = [('cb', wt.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            'CommitTotal', 'CommitLimit', 'CommitPeak', 'PhysicalTotal', 'PhysicalAvailable',
            'SystemCache', 'KernelTotal', 'KernelPaged', 'KernelNonpaged', 'PageSize')
    ] + [(name, wt.DWORD) for name in ('HandleCount', 'ProcessCount', 'ThreadCount')]


def _kernel():
    if os.name != 'nt':
        raise SafeError('Memory inspection requires Windows.')
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
    k.OpenProcess.restype = wt.HANDLE
    k.CloseHandle.argtypes = (wt.HANDLE,)
    k.CloseHandle.restype = wt.BOOL
    k.GetProcessTimes.argtypes = (wt.HANDLE,) + (ctypes.POINTER(wt.FILETIME),) * 4
    k.GetProcessTimes.restype = wt.BOOL
    k.WaitForSingleObject.argtypes = (wt.HANDLE, wt.DWORD)
    k.WaitForSingleObject.restype = wt.DWORD
    k.ProcessIdToSessionId.argtypes = (wt.DWORD, ctypes.POINTER(wt.DWORD))
    k.ProcessIdToSessionId.restype = wt.BOOL
    k.K32GetProcessMemoryInfo.argtypes = (wt.HANDLE, ctypes.POINTER(_Counters), wt.DWORD)
    k.K32GetProcessMemoryInfo.restype = wt.BOOL
    k.K32EmptyWorkingSet.argtypes = (wt.HANDLE,)
    k.K32EmptyWorkingSet.restype = wt.BOOL
    k.GlobalMemoryStatusEx.argtypes = (ctypes.POINTER(_MemoryStatus),)
    k.GlobalMemoryStatusEx.restype = wt.BOOL
    k.K32GetPerformanceInfo.argtypes = (ctypes.POINTER(_PerformanceInfo), wt.DWORD)
    k.K32GetPerformanceInfo.restype = wt.BOOL
    return k


def _session(k, pid):
    value = wt.DWORD()
    return value.value if k.ProcessIdToSessionId(pid, ctypes.byref(value)) else None


def _system(k):
    info = _MemoryStatus()
    info.dwLength = ctypes.sizeof(info)
    if not k.GlobalMemoryStatusEx(ctypes.byref(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    status = {'pressure': int(info.dwMemoryLoad), 'total': int(info.ullTotalPhys),
              'available': int(info.ullAvailPhys)}
    perf = _PerformanceInfo()
    perf.cb = ctypes.sizeof(perf)
    if k.K32GetPerformanceInfo(ctypes.byref(perf), perf.cb) and perf.CommitLimit and perf.PageSize:
        status['commit_used'] = perf.CommitTotal * perf.PageSize
        status['commit_limit'] = perf.CommitLimit * perf.PageSize
        status['commit_free'] = max(0, status['commit_limit'] - status['commit_used'])
    status['warning'] = memory_warning(status)
    return status


def memory_warning(status):
    # Give a new desktop some headroom. Cap both thresholds on smaller PCs.
    low_ram = status['available'] <= min(2048 * MIB, status['total'] // 5)
    limit = status.get('commit_limit', 0)
    low_commit = limit and status['commit_free'] <= min(3072 * MIB, limit // 5)
    if low_commit:
        return 'both' if low_ram else 'commit'
    return 'ram' if low_ram else ''


def launch_memory():
    # This advisory must not prevent a launch if counters are unavailable.
    if os.name == 'nt':
        try:
            return _system(_kernel())
        except (OSError, AttributeError):
            pass
    return {}


def _visible_order():
    user = ctypes.WinDLL('user32', use_last_error=True)
    proc_type = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    user.EnumWindows.argtypes = (proc_type, wt.LPARAM)
    user.EnumWindows.restype = wt.BOOL
    user.IsWindowVisible.argtypes = (wt.HWND,)
    user.IsWindowVisible.restype = wt.BOOL
    user.GetWindowThreadProcessId.argtypes = (wt.HWND, ctypes.POINTER(wt.DWORD))
    user.GetWindowThreadProcessId.restype = wt.DWORD
    visible = {}

    @proc_type
    def collect(hwnd, _):
        if user.IsWindowVisible(hwnd):  # Include owned dialogs; auto trim must be conservative.
            pid = wt.DWORD()
            if user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)):
                visible.setdefault(pid.value, len(visible))
        return True

    if not user.EnumWindows(collect, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    user.GetForegroundWindow.restype = wt.HWND
    foreground = user.GetForegroundWindow()
    if foreground:
        pid = wt.DWORD()
        if user.GetWindowThreadProcessId(foreground, ctypes.byref(pid)) and pid.value in visible:
            visible[pid.value] = -1
    return visible


def _visible_pids():
    return set(_visible_order())


def _parent_exited(k, pid):
    if not pid:
        return False
    handle = k.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        return ctypes.get_last_error() == 87  # ERROR_INVALID_PARAMETER: PID is gone
    try:
        # A terminated process object may still have outstanding handles.
        return k.WaitForSingleObject(handle, 0) == 0
    finally:
        k.CloseHandle(handle)


def _rows(k):
    current = _session(k, os.getpid())
    if current is None:
        raise SafeError('Cannot identify the Windows session safely.')
    result = []
    uncertain = False
    try:
        try:
            observed = windows._read_processes()
        except subprocess.CalledProcessError:
            # A transient CIM failure can otherwise reset the idle minute and
            # show another notice. Discard partial output. Never reuse old PIDs.
            observed = windows._read_processes()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SafeError('Windows process enumeration was unavailable.') from exc
    for row in observed:
        name = row['name'].lower()
        image = row.get('image')
        if name == 'chatgpt.exe' and image and not windows._DESKTOP_PATH.search(image):
            continue
        session = _session(k, row['pid'])
        if session is not None and session != current:
            continue
        if session is None or not row.get('creation') or not row.get('line') or not image:
            uncertain |= name == 'chatgpt.exe'
            continue
        owner = windows._same_owner(row['pid'], row['creation'])
        if owner is False:
            continue
        if owner is not True:
            uncertain |= name == 'chatgpt.exe'
            continue
        try:
            argv = windows._command_line(row['line'])
        except OSError:
            uncertain |= name == 'chatgpt.exe'
            continue
        kind = windows._switches(argv, '--type')
        detached = (name == 'chatgpt.exe' and kind == ['crashpad-handler']
                    and _parent_exited(k, row['parent']))
        if name == 'chatgpt.exe' and (not kind or detached):
            # Refuse path spoofing: a root must have the corresponding registered MSIX identity.
            package = windows._package_family(row['pid'],row['creation'])
            match = windows._DESKTOP_PATH.search(image)
            if package is None:
                uncertain=True
                continue
            if not match or package.casefold() != '_'.join(match.groups()).casefold():
                continue
        result.append({**row, 'argv': argv, 'detached': detached})
    return result, uncertain


def _filetime(ft):
    return (ft.dwHighDateTime << 32) + ft.dwLowDateTime


def _counters(k, handle):
    # EX2 separates private resident pages from shared pages and from
    # private commit. Older Windows builds may only fill the EX prefix.
    info = _CountersEx2()
    info.cb = ctypes.sizeof(info)
    info.PrivateWorkingSetSize = ctypes.c_size_t(-1).value
    resident = None
    if k.K32GetProcessMemoryInfo(handle, ctypes.byref(info), info.cb):
        if info.cb >= ctypes.sizeof(_CountersEx2) and info.PrivateWorkingSetSize <= info.WorkingSetSize:
            resident = int(info.PrivateWorkingSetSize)
    else:
        info = _Counters()
        info.cb = ctypes.sizeof(info)
        if not k.K32GetProcessMemoryInfo(handle, ctypes.byref(info), info.cb):
            raise ctypes.WinError(ctypes.get_last_error())
    return int(info.WorkingSetSize), int(info.PrivateUsage), resident


def _read_member(k, member, trim=False):
    """The handle is checked against its creation timestamp before every action."""
    if windows._same_owner(member.pid, member.creation) is not True:
        raise OSError('Process identity is no longer verified')
    current = _session(k, os.getpid())
    if current is None or _session(k, member.pid) != current:
        raise OSError('Process session changed')
    rights = 0x00100000 | 0x1000 | (0x0100 if trim else 0)  # SYNCHRONIZE, QUERY_LIMITED_INFORMATION, optional SET_QUOTA
    handle = k.OpenProcess(rights, False, member.pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        creation, exit_time, kernel_time, user_time = (wt.FILETIME() for _ in range(4))
        if not k.GetProcessTimes(handle, ctypes.byref(creation), ctypes.byref(exit_time), ctypes.byref(kernel_time), ctypes.byref(user_time)):
            raise ctypes.WinError(ctypes.get_last_error())
        if abs(_filetime(creation) - member.creation) > 9 or k.WaitForSingleObject(handle, 0) != 0x102:  # WAIT_TIMEOUT = still running
            raise OSError('Process changed or exited')
        before, private, resident = _counters(k, handle)
        if trim:
            if not member.trimmable:
                raise OSError('Worker processes are not eligible for trimming')
            if not k.K32EmptyWorkingSet(handle):
                raise ctypes.WinError(ctypes.get_last_error())
        after, after_private, resident = _counters(k, handle) if trim else (before, private, resident)
        return {'working': after, 'private': after_private, 'resident': resident, 'before': before,
                'cpu': (_filetime(kernel_time) + _filetime(user_time)) / 10_000_000}
    finally:
        k.CloseHandle(handle)


def group_identity(members):
    pairs = sorted((m.pid, m.creation) for m in members)
    return hashlib.sha256(repr(pairs).encode()).hexdigest() if members else ''


def _collect(profiles, *, include_unassigned=False):
    k = _kernel()
    rows, uncertain = _rows(k)
    groups = assign_members(profiles, rows)
    try:
        visible = _visible_order()
    except OSError:
        visible = None
    system = _system(k)
    reports = []
    have_resident = True
    for profile in profiles:
        members = groups[profile.id]
        roots = [m for m in members if m.root]
        state = ('unknown' if uncertain else 'absent') if not roots else (
            'unknown' if visible is None else 'running' if any(m.pid in visible for m in members) else 'background')
        # Only app windows count toward the launch order, never an editor or worker.
        rank = min((visible[m.pid] for m in members if m.trimmable and visible and m.pid in visible),
                   default=None)
        working = private = desktop_working = resident = 0
        cpu = 0.0
        failed = 0
        for member in members:
            try:
                value = _read_member(k, member)
            except OSError:
                failed += 1
                continue
            working += value['working']
            private += value['private']
            if value.get('resident') is None:
                have_resident = False
            else:
                resident += value['resident']
            cpu += value['cpu']
            if member.trimmable:
                desktop_working += value['working']
        # Only a stable, complete set is eligible for trend/auto analysis.
        identity = group_identity(members)
        reports.append({'id': profile.id, 'state': state, 'window_rank': rank,
                        'working': working, 'private': private, 'ram': resident,
                        'detached': sum(m.detached for m in members),
                        'cleanup_only': bool(members and not roots and visible is not None
                            and all(m.detached and m.pid not in visible for m in members)),
                        'desktop_working': desktop_working, 'cpu': cpu, 'identity': identity,
                        'root_identity': group_identity(roots),
                        'count': len(members), 'measured': len(members)-failed, 'partial': bool(failed or uncertain), 'roots': len(roots)})
    # Never mix counter types in the dashboard totals.
    if not have_resident:
        for row in reports:
            row['ram'] = row['working']
    data = {'system': system, 'profiles': reports, 'time': time.time(),
            'ram_kind': 'private_ws' if have_resident else 'working_set'}
    if include_unassigned:
        # Report other packaged processes separately. They never become stop
        # or trim targets merely because another profile's desktop closed.
        assigned = {m.pid for group in groups.values() for m in group}
        data['unassigned'] = sum(1 for r in rows if r['pid'] not in assigned and
            (windows._package_family(r['pid'], r['creation']) or '').casefold().startswith('openai.codex_'))
    return k, groups, data


def report(profiles):
    return _collect(profiles, include_unassigned=True)[2]


def desktop_roots(profiles,key):
    k=_kernel()
    rows, uncertain=_rows(k)
    groups=assign_members(profiles,rows)
    if key not in groups:
        raise SafeError('Unknown profile ID.')
    if uncertain:
        raise SafeError('Desktop ownership is incomplete. No process action was taken; retry shortly.')
    session=_session(k,os.getpid())
    members=groups[key]
    try:
        visible = _visible_pids() if any(m.root for m in members) else set()
    except OSError as exc:
        raise SafeError('Window visibility could not be verified. No process action was taken.') from exc
    # Conservatively treat every root in the selected group as visible when
    # a recognized desktop descendant or root has a visible window/dialog.
    group_visible = any(m.trimmable and m.pid in visible for m in members)
    def descriptor(m):
        # A string preserves precision when the PowerShell JSON bridge decodes it.
        return {'ProcessId':m.pid,'CreationFileTime':str(m.creation),'ExecutablePath':m.image,'SessionId':session,'Visible':bool(group_visible if m.root else m.pid in visible)}
    return {'processes':[descriptor(m) for m in members if m.root],
            'members':[descriptor(m) for m in members]}


def boost(profiles, key, *, auto=False, expected=None):
    k, groups, snapshot = _collect(profiles)
    row = next((r for r in snapshot['profiles'] if r['id'] == key), None)
    if row is None:
        raise SafeError('Unknown profile ID.')
    if row['roots'] != 1 or row['partial'] or row['state'] not in ('running', 'background'):
        raise SafeError('Profile memory ownership is incomplete or ambiguous. Nothing was trimmed.')
    if expected and row['identity'] != expected:
        raise SafeError('Profile processes changed. Nothing was trimmed.')
    if auto and (snapshot['system']['pressure'] < PRESSURE or row['state'] != 'background' or row['desktop_working'] < MIN_TRIM):
        raise SafeError('Auto Boost conditions no longer hold. Nothing was trimmed.')
    desktop_pids = {m.pid for m in groups[key] if m.trimmable}
    trimmed = skipped = before = after = 0
    for member in groups[key]:
        if not member.trimmable:
            continue
        try:
            if auto and desktop_pids.intersection(_visible_pids()):
                break  # user has opened the window since selection
            value = _read_member(k, member, trim=True)
        except OSError:
            skipped += 1
            continue
        trimmed += 1
        before += value['before']
        after += value['working']
    return {'trimmed': trimmed, 'skipped': skipped, 'before': before, 'after': after,
            'note': 'Immediate measured working-set change only; this does not free private allocations or fix leaks.'}


class WatchTracker:
    """In-session samples only; no telemetry, no force restart, no daemon."""
    def __init__(self):
        self.history = defaultdict(lambda: deque(maxlen=61))
        self.cooldowns = {}

    def observe(self, snapshot):
        now = snapshot['time']
        current = set()
        for row in snapshot['profiles']:
            key = row['id']
            current.add(key)
            hist = self.history[key]
            if row['partial'] or not row['identity'] or row['roots'] != 1 or row['state'] not in ('running', 'background'):
                hist.clear()
                continue
            if hist and (hist[-1][1]['identity'] != row['identity'] or now <= hist[-1][0] or now - hist[-1][0] > INTERVAL * 3):
                hist.clear()
            if not hist or now - hist[-1][0] >= 15:
                hist.append((now, row.copy()))
        for key in set(self.history) - current:
            del self.history[key]

    def trend(self, key):
        samples = list(self.history.get(key, ()))
        if len(samples) < 6 or samples[-1][0] - samples[0][0] < LEAK_SPAN:
            return 'collecting'
        # Stable process group, sustained growth, meaningful absolute and relative change.
        values = [r['private'] for _, r in samples]
        growth = values[-1] - values[0]
        rising = sum(b >= a for a, b in zip(values, values[1:]))
        if growth >= max(128 * MIB, values[0] * .20) and rising >= (len(values)-1)*.8:
            return 'growth suspected'
        return 'no trend flagged'

    def eligible(self, snapshot):
        if snapshot['system']['pressure'] < PRESSURE:
            return []
        now = snapshot['time']
        candidates = []
        for row in snapshot['profiles']:
            key = row['id']
            hist = self.history.get(key, ())
            if (row['partial'] or row['roots'] != 1 or row['state'] != 'background' or row['desktop_working'] < MIN_TRIM
                    or len(hist) < 2 or now - self.cooldowns.get(key, -COOLDOWN) < COOLDOWN):
                continue
            t0, prev = hist[-2]
            t1, last = hist[-1]
            elapsed = t1 - t0
            # Low aggregate CPU usage is a heuristic, not proof of no active job.
            if t1 == now and prev['state'] == 'background' and last['state'] == 'background' and last['identity'] == row['identity'] and elapsed >= 30:
                delta = last['cpu'] - prev['cpu']
                if 0 <= delta <= elapsed * .02:
                    candidates.append(row)
        return sorted(candidates, key=lambda r: r['desktop_working'], reverse=True)
