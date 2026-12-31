"""Explicit background stop. Never accept arbitrary PIDs or discover new targets after approval."""
from contextlib import ExitStack
import os
import time
from ctypes import wintypes as wt

from . import memory, windows
from .common import SafeError

_CHANGED = 'Profile processes changed. Refresh and review the profile again.'
_INCOMPLETE = 'Process ownership is incomplete. Refresh and retry.'
_WAIT_TIMEOUT = 0x102


def _snapshot(k, profiles, key, expected):
    rows, uncertain = memory._rows(k)
    members = memory.assign_members(profiles, rows).get(key, [])
    if uncertain:
        raise SafeError(_INCOMPLETE)
    if (not expected or memory.group_identity(members) != expected or not members or
            (sum(m.root for m in members) != 1 and not all(m.detached for m in members))):
        raise SafeError(_CHANGED)
    pids = {m.pid for m in members}
    # A nested desktop, conflicting flags or an ambiguous worker must not be
    # treated as a verified child, even if its parent PID appears in the tree.
    if any(r['parent'] in pids and r['pid'] not in pids for r in rows):
        raise SafeError(_INCOMPLETE)
    _check_windows(pids)
    return members


def _check_windows(pids):
    try:
        if pids.intersection(memory._visible_pids()):
            raise SafeError('A window is visible. Close the profile window first.')
    except OSError as exc:
        raise SafeError('Window visibility could not be verified.') from exc


def _alive(k, handle, timeout=0):
    result = k.WaitForSingleObject(handle, timeout)
    if result not in (0, _WAIT_TIMEOUT):
        raise SafeError('Could not verify process exit. Refresh to check the profile.')
    return result == _WAIT_TIMEOUT


def _pin(k, stack, members):
    """Keep handles open across revalidation and exit, including orphaned children."""
    # A cleanup-only group contains verified, detached Crashpad handlers.
    root = next((m for m in members if m.root), members[0])
    family = '_'.join(windows._DESKTOP_PATH.search(root.image).groups()).casefold()
    session = memory._session(k, os.getpid())
    handles = {}
    for m in members:
        # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_TERMINATE
        h = k.OpenProcess(0x00101001, False, m.pid)
        if not h:
            raise SafeError('Cannot access every process. No process was stopped.')
        stack.callback(k.CloseHandle, h)
        if (session is None or memory._session(k, m.pid) != session
                or abs(windows._creation_timestamp(k, h) - m.creation) > 9
                or windows._same_owner(m.pid, m.creation) is not True
                or (windows._package_family(m.pid, m.creation) or '').casefold() != family
                or not _alive(k, h)):
            raise SafeError(_INCOMPLETE)
        handles[m.pid] = h
    return handles


def _end(k, handle):
    if _alive(k, handle) and not k.TerminateProcess(handle, 1) and _alive(k, handle):
        raise SafeError('Windows refused to stop a process. Refresh to check what remains.')


def background(profiles, key, expected, *, before_exit=None):
    """Caller holds the manager lock. expected identifies the group shown at confirmation."""
    k = memory._kernel()
    k.TerminateProcess.argtypes = (wt.HANDLE, wt.UINT)
    k.TerminateProcess.restype = wt.BOOL
    with ExitStack() as stack:
        members = _snapshot(k, profiles, key, expected)
        handles = _pin(k, stack, members)
        root = next((m for m in members if m.root), None)
        # Re-enumerate after acquiring every handle. No new targets are admitted.
        if set(_snapshot(k, profiles, key, expected)) != set(members):
            raise SafeError(_CHANGED)
        if not all(_alive(k, h) for h in handles.values()):
            raise SafeError(_CHANGED)
        pids = set(handles)
        if before_exit is not None:
            before_exit()
        _check_windows(pids)
        if root:
            _end(k, handles[root.pid])
            if _alive(k, handles[root.pid], 5000):
                raise SafeError('Desktop exit was not confirmed. No helpers were stopped manually.')

        # Give helpers a common grace period, then stop only pinned survivors.
        deadline = time.monotonic() + 1.5
        for m in reversed(members):
            if m.root or not _alive(k, handles[m.pid], max(0, int((deadline-time.monotonic())*1000))):
                continue
            _check_windows(pids)
            _end(k, handles[m.pid])
        deadline = time.monotonic() + 5
        if any(_alive(k, h, max(0, int((deadline-time.monotonic())*1000))) for h in handles.values()):
            raise SafeError('Some processes may still be active. Refresh to check the profile.')
        rows, uncertain = memory._rows(k)
        if uncertain or memory.assign_members(profiles, rows).get(key) or any(r['parent'] in pids for r in rows):
            raise SafeError('The original processes exited, but the final state is uncertain. Refresh and check again.')
        result = {'exited': len(handles)}
        if not root:
            result['cleanup_only'] = True
        return result
