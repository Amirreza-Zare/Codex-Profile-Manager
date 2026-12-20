"""Profile registry and safe local paths; no account or credential data access."""
from __future__ import annotations
import json
import os
import ntpath
import shutil
import stat
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

class SafeError(Exception):
    """An operation stopped before taking an unsafe action."""


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    mode: str
    path: Path
    user_data: Path | None = None


def _check_component(path: Path) -> None:
    try:
        entry = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(entry.st_mode) or getattr(entry, 'st_file_attributes', 0) & 0x400:
        raise SafeError('Symbolic links and junctions are outside the supported profile layout.')
    if stat.S_ISREG(entry.st_mode) and entry.st_nlink > 1:
        raise SafeError('A hard-linked local file is not supported.')


def safe(root: Path, rel: str | Path) -> Path:
    root = Path(root)
    if not root.is_absolute():
        raise SafeError('Profile root must be absolute.')
    path = PureWindowsPath(str(rel))
    text = str(rel).replace('\\', '/')
    raw_parts = text.split('/')
    if path.anchor or any(part in ('', '.', '..') for part in raw_parts):
        raise SafeError('Unsafe relative path.')
    for part in raw_parts:
        if (part.endswith((' ', '.')) or ntpath.isreserved(part)
                or any(ord(char) < 32 or char in '<>:"|?*' for char in part)):
            raise SafeError('Unsafe Windows path component.')
    for parent in reversed(root.parents):
        _check_component(parent)
    _check_component(root)
    candidate = root
    for part in raw_parts:
        candidate = candidate / part
        _check_component(candidate)
    return candidate


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        return default


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def _replace_file(temporary, path):
    if os.name == 'nt' and path.is_file():
        import ctypes
        from ctypes import wintypes
        replace = ctypes.WinDLL('kernel32', use_last_error=True).ReplaceFileW
        replace.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                            wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p]
        replace.restype = wintypes.BOOL
        if not replace(str(path), str(temporary), None, 0, None, None):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        os.replace(temporary, path)


def atomic_write(path: Path, content: bytes | Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.cpm-', suffix='.tmp', delete=False) as stream:
        temporary = Path(stream.name)
        try:
            if isinstance(content, bytes):
                stream.write(content)
            else:
                with content.open('rb') as source:
                    shutil.copyfileobj(source, stream, 1024 * 1024)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            _replace_file(temporary, path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


def profiles_from_registry(root: Path, native_path: Path) -> list[Profile]:
    data = read_json(safe(root, 'profiles.json'))
    if not isinstance(data, dict) or data.get('Version') != 1 or not isinstance(data.get('Profiles'), list):
        raise SafeError('profiles.json does not match the version 3.1 profile registry.')
    results = []
    seen = set()
    for item in data['Profiles']:
        if not isinstance(item, dict):
            raise SafeError('Invalid registry entry.')
        key = item.get('Id')
        mode = item.get('Mode')
        name = item.get('Name')
        if not isinstance(key, str) or key.casefold() in seen or not isinstance(name, str) or not name.strip():
            raise SafeError('Invalid or duplicate profile in profiles.json.')
        seen.add(key.casefold())
        if key == 'native' and mode == 'Native':
            results.append(Profile(key, name, mode, native_path))
            continue
        try:
            valid = str(uuid.UUID(key)) == key.lower()
        except ValueError:
            valid = False
        if mode != 'Isolated' or not valid:
            raise SafeError('Invalid isolated profile ID or mode in profiles.json.')
        results.append(Profile(key, name, mode, safe(root, f'profiles/{key}/codex-home'),
                               safe(root, f'profiles/{key}/user-data')))
    return results

