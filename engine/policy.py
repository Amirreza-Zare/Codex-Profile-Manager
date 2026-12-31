"""Per-registration stop intent and the user's optional background policy."""
import math
import os
from pathlib import Path
import subprocess
import sys
import time

from . import activity
from .common import SafeError, atomic_write, json_bytes, read_json, safe


def load(root):
    data = read_json(safe(root, 'v4/window-policy.json'), {})
    if not isinstance(data, dict):
        raise SafeError('Auto-stop settings are unreadable.')
    data.setdefault('enabled', False)
    data.setdefault('language', 'en')
    data.setdefault('profiles', {})
    data.setdefault('generation', 0)
    if (type(data['enabled']) is not bool or data['language'] not in ('en', 'fa')
            or not isinstance(data['profiles'], dict) or type(data['generation']) is not int
            or any(not isinstance(item, dict) or type(item.get('stopped')) is not bool
                   or type(item.get('at')) not in (int,float) or not math.isfinite(item['at'])
                   or ('stop_at' in item and (type(item['stop_at']) not in (int,float)
                       or not math.isfinite(item['stop_at']))) for item in data['profiles'].values())):
        raise SafeError('Invalid auto-stop settings.')
    return data


def save(root, data):
    # Writers hold the existing v4 manager lock.
    atomic_write(safe(root, 'v4/window-policy.json'), json_bytes(data))


def configure(root, enabled, language):
    data = load(root)
    data.update(enabled=enabled, language=language, generation=data['generation']+1)
    save(root, data)


def record(root, key, stopped, reason):
    data = load(root)
    old = data['profiles'].get(key, {})
    event = {'stopped': stopped, 'at': time.time(), 'reason': reason}
    if stopped and reason == 'automatic' and old.get('stopped'):
        # Cleaning up a silently returned process is not a new user visit.
        event['stop_at'] = old.get('stop_at', old['at'])
    data['profiles'][key] = event
    save(root, data)


def stopped(root, key):
    return load(root)['profiles'].get(key, {}).get('stopped', False)


def smart_target(settings, report, status=None):
    """Choose one registered ID. Never reassign the native data directory."""
    rows = report['profiles']
    if not rows or len({r['id'] for r in rows}) != len(rows):
        return None
    if any(r['state'] not in ('running', 'background', 'absent')
                       or r['partial'] or r['roots'] != int(r['state'] != 'absent') for r in rows):
        return None
    events = settings['profiles']

    def event(row):
        return events.get(row['id'], {})

    def recent(row):
        record = event(row)
        return record.get('stop_at', record.get('at', 0))

    def pick(row, reason):
        return {'id': row['id'], 'reason': reason}

    def latest(candidates):
        stamp = max(map(recent, candidates))
        matches = [r for r in candidates if recent(r) == stamp]
        return matches[0] if len(matches) == 1 else None

    # While an app window is open, use Windows foreground/stacking order even
    # when the user switched profiles outside the manager or Auto-stop is off.
    visible = [r for r in rows if r['state'] == 'running']
    if visible:
        if any(r.get('window_rank') is None for r in visible):
            return None
        def rank(row):
            return (row['window_rank'], -recent(row))
        return pick(min(visible, key=rank), 'window')
    background = [r for r in rows if r['state'] == 'background' and not event(r).get('stopped')]
    if background:
        # A foreground observation outranks an older launch only for the same
        # live root. A PID reuse or a newly opened account supersedes it.
        focus = (status or {}).get('focus')
        if settings['enabled'] and isinstance(focus, dict):
            at = focus.get('at')
            if (type(at) in (float, int) and math.isfinite(at)
                    and max(map(recent, background)) <= at <= time.time()):
                for r in background:
                    if (r['id'] == focus.get('id') and r.get('root_identity')
                            and r['root_identity'] == focus.get('root')):
                        return pick(r, 'background')
        last = latest(background)
        return pick(last, 'background') if last else None
    # A previous Stop can coexist with a returning windowless process. Do
    # not launch any account on the strength of such an ambiguous transition.
    if any(r['roots'] for r in rows):
        return None
    known = [r for r in rows if event(r)]
    if known:
        last = latest(known)
        if last is None:
            return None
        return pick(last, 'stopped' if event(last)['stopped'] else 'recent')
    first = next((r for r in rows if r['id'] == 'native'), None)
    if first is not None or len(rows) == 1:
        return pick(first or rows[0], 'initial')
    return None


def watcher_status(root):
    try:
        info = read_json(safe(root, 'v4/auto-status.json'), {})
        if isinstance(info, dict) and 0 <= time.time()-float(info.get('at',0)) < 45:
            return info
    except (OSError, ValueError, TypeError, SafeError):
        pass
    return {}


def decorate(root, profiles, report):
    settings = load(root)
    status = watcher_status(root) if settings['enabled'] else {}
    report['smart'] = smart_target(settings, report, status)
    report['automatic'] = {'enabled': settings['enabled'], 'running': bool(status),
                           'language': settings['language']}
    by_key = {p.id:p for p in profiles}
    for row in report['profiles']:
        key = row['id']
        event = settings['profiles'].get(key, {})
        row['stopped'] = event.get('stopped', False)
        row['activity'] = activity.check(by_key[key]) if row['state']=='background' or row.get('cleanup_only') else None
        row['timer'] = None
        timers = status.get('waiting')
        item = timers.get(key) if isinstance(timers,dict) else None
        if (row['state']=='background' and row['activity']=='idle' and isinstance(item,dict)
                and item.get('root')==row.get('root_identity') and type(item.get('deadline')) in (int,float)):
            row['timer'] = max(0, round(item['deadline'] - time.time()))
    return report


def ensure_watcher(root, native):
    if os.name!='nt' or not load(root)['enabled']:
        return
    if watcher_status(root):
        return
    # Only the actual local registry is eligible. Never start a monitor for
    # a fixture or for another user's data.
    if root != Path(os.environ['LOCALAPPDATA'])/'CodexProfileManager' or native != Path.home()/'.codex':
        return
    runner = Path(__file__).resolve().parents[1]/'run_manager.py'
    # When run from a Store app, a direct child inherits its notification
    # identity. Start the regular desktop watcher through the user's shell.
    from .toasts import packaged
    if packaged():
        shell = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
        start = Path(__file__).resolve().with_name('Start-Tray.ps1')
        subprocess.Popen([str(shell), '-STA', '-NoProfile', '-NonInteractive', '-WindowStyle', 'Hidden',
                          '-ExecutionPolicy', 'RemoteSigned', '-File', str(start), sys.executable],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         cwd=runner.parent, close_fds=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return
    subprocess.Popen([sys.executable,'-I','-B',str(runner),'auto-watch'],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     cwd=runner.parent, close_fds=True, creationflags=subprocess.CREATE_NO_WINDOW)
