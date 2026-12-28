"""Version-compatible registry; only registration metadata and new isolated config.
Never delete, read, copy or alter chat databases, history, credentials or backups.
"""
from __future__ import annotations
from contextlib import contextmanager
import os
import re
import time
import tomllib
import unicodedata
import uuid
from pathlib import Path
from .common import SafeError, atomic_write, json_bytes, profiles_from_registry, read_json, safe
from . import policy


@contextmanager
def manager_lock(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with safe(root, 'operation.lock').open('a+b') as stream:
        try:
            if os.name == 'nt':
                import msvcrt
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise SafeError('Another manager operation is in progress.') from exc
        yield


def name_value(name):
    name = str(name).strip()
    if not name or len(name) > 64 or any(unicodedata.category(c).startswith('C') or c in '\\/:*?"<>|' for c in name):
        raise SafeError('Use 1–64 visible characters; no path separators, quotes or control characters.')
    return name


def public_caption(name):
    return ''.join(' ' if unicodedata.category(c).startswith('C') else c for c in str(name))[:64]


def legacy_guard(root, key):
    """Check only legacy journal status, not snapshots. Fail closed if unreadable."""
    folder = safe(root, 'v4/backups')
    if not folder.is_dir():
        return
    for p in folder.iterdir():
        if not re.fullmatch(r'[0-9a-f]{32}', p.name):
            continue
        j = read_json(safe(folder, f'{p.name}/journal.json'))
        if not isinstance(j, dict) or j.get('status') not in ('prepared','restoring','committed','rolled-back','restored','aborted'):
            raise SafeError('A legacy recovery journal could not be verified. Resolve it in the old manager first.')
        if j.get('status') in ('prepared','restoring') and (key is None or not isinstance(j.get('profiles'),list) or key in j['profiles']):
            raise SafeError('A previous Sync needs recovery. Resolve it with the original manager before continuing.')


def _save(root, data):
    atomic_write(safe(root, 'profiles.json'), json_bytes(data))


def initialize(root, native_home):
    with manager_lock(safe(root,'v4')):
        registry = safe(root,'profiles.json')
        if not registry.exists():
            _save(root, {'Version':1,'Profiles':[{'Id':'native','Mode':'Native','Name':'Existing Codex','Email':''}]})
        return list_public(root,native_home)


def list_public(root,native_home):
    return [{'Id':p.id,'Name':public_caption(p.name),'Mode':p.mode} for p in profiles_from_registry(root,native_home)]


def lookup(root,native_home,key):
    p = next((p for p in profiles_from_registry(root,native_home) if p.id == key), None)
    if p is None:
        raise SafeError('Profile is not registered. Refresh the manager.')
    return p


def add(root,native_home,name,consent):
    if not consent:
        raise SafeError('Creating an isolated profile requires acknowledgment of file-based credential storage.')
    name = name_value(name)
    with manager_lock(safe(root,'v4')):
        legacy_guard(root,None)
        profiles_from_registry(root,native_home)
        data = read_json(safe(root,'profiles.json'))
        key = str(uuid.uuid4())
        directory = safe(root,f'profiles/{key}')
        home = safe(directory,'codex-home')
        home.mkdir(parents=True, exist_ok=False)
        safe(directory,'user-data').mkdir(exist_ok=False)
        # Only a NEW isolated config. Never read or copy auth.json or change an existing config.
        with safe(home,'config.toml').open('x',encoding='utf-8',newline='\n') as f:
            f.write('cli_auth_credentials_store = "file"\n')
        data['Profiles'].append({'Id':key,'Mode':'Isolated','Name':name,'Email':''})
        _save(root,data)
        return {'Id':key,'Mode':'Isolated','Name':name}


def rename(root,native_home,key,name):
    name = name_value(name)
    with manager_lock(safe(root,'v4')):
        legacy_guard(root,key)
        lookup(root,native_home,key)
        data=read_json(safe(root,'profiles.json'))
        for item in data['Profiles']:
            if item['Id']==key:
                item['Name']=name
        _save(root,data)
    return {'Id':key,'Name':name}


def remove(root,native_home,key):
    with manager_lock(safe(root,'v4')):
        legacy_guard(root,key)
        lookup(root,native_home,key)
        data=read_json(safe(root,'profiles.json'))
        data['Profiles']=[item for item in data['Profiles'] if item['Id']!=key]
        _save(root,data)
    return {'Id':key}  # Registration only: never remove stored data.


def guard(root,native_home,key,*,launch=False,confirmed=False,smart=False):
    with manager_lock(safe(root,'v4')):
        p=lookup(root,native_home,key)
        legacy_guard(root,key)
        if smart:
            from . import memory
            # The shortcut contains no profile ID. Recheck the selection under
            # the same lock used for registration, Stop and other launches.
            live = memory.report(profiles_from_registry(root,native_home))
            choice = policy.smart_target(policy.load(root), live, policy.watcher_status(root))
            if not launch or not choice or choice['id'] != key:
                raise SafeError('The launch target changed. Try ChatGPT Smart again.')
        if launch and not smart and policy.stopped(root,key) and not confirmed:
            raise SafeError('This profile was stopped. Use Open and confirm reopening first.')
        if launch and p.mode=='Isolated':
            folder = safe(root,f'profiles/{key}')
            cfg = safe(folder,'codex-home/config.toml')
            if not cfg.is_file():
                raise SafeError('Isolated configuration missing. No credentials were changed. Inspect the profile locally.')
            try:
                with cfg.open('rb') as f:
                    settings=tomllib.load(f)
            except (OSError,ValueError) as exc:
                raise SafeError('Isolated configuration cannot be verified; it was not changed.') from exc
            if settings.get('cli_auth_credentials_store')!='file':
                raise SafeError('This profile does not use isolated file-based credential storage. No settings were changed.')
            if settings.get('sqlite_home') is not None:
                value=settings['sqlite_home']
                if not isinstance(value,str) or not Path(value).is_absolute() or Path(value).resolve()!=p.path.resolve():
                    raise SafeError('Isolated profile redirects local storage. No settings were changed.')
            if any(os.environ.get(key) for key in ('CODEX_SQLITE_HOME','OPENAI_API_KEY','CODEX_API_KEY')):
                raise SafeError('An inherited storage or API credential override is set. Use a normal desktop environment; values were not logged.')
            safe(folder,'user-data')
            safe(folder,'launch.vbs')
        # Maintain the old launch reservation format to prevent a legacy Sync from racing a managed launch.
        path=safe(root,'v4/launches.json')
        now=time.time()
        old=read_json(path,{})
        if not isinstance(old,dict):
            raise SafeError('Legacy launch reservation is invalid.')
        active={k:v for k,v in old.items() if isinstance(v,(int,float)) and now<v<now+60}
        active[key]=now+25
        atomic_write(path,json_bytes(active))
        if launch and not smart:
            policy.record(root,key,False,'open')
        return {'profile':key}


def smart_opened(root, native_home, key):
    """The launcher holds the per-profile mutex until a real window is present."""
    from . import memory
    with manager_lock(safe(root, 'v4')):
        profiles = profiles_from_registry(root, native_home)
        legacy_guard(root, key)
        rows = memory.desktop_roots(profiles, key)['processes']
        if len(rows) != 1 or not rows[0]['Visible']:
            raise SafeError('The selected window was not confirmed. Stop status was preserved.')
        policy.record(root, key, False, 'open')
        return {'profile': key}
