"""Per-registration stop intent and the user's optional background policy."""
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
                   or type(item.get('at')) not in (int,float) for item in data['profiles'].values())):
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
    data['profiles'][key] = {'stopped': stopped, 'at': time.time(), 'reason': reason}
    save(root, data)


def stopped(root, key):
    return load(root)['profiles'].get(key, {}).get('stopped', False)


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
    report['automatic'] = {'enabled': settings['enabled'], 'running': bool(status)}
    by_key = {p.id:p for p in profiles}
    for row in report['profiles']:
        key = row['id']
        event = settings['profiles'].get(key, {})
        row['stopped'] = event.get('stopped', False)
        row['activity'] = activity.check(by_key[key]) if row['state']=='background' else None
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
    subprocess.Popen([sys.executable,'-I','-B',str(runner),'auto-watch'],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     cwd=runner.parent, close_fds=True, creationflags=subprocess.CREATE_NO_WINDOW)
