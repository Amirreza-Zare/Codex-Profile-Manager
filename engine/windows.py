"""Minimal OS process metadata. No remote process memory or environment reads."""
from __future__ import annotations
import base64
import ctypes
import ctypes.wintypes as wt
import json
import os
from pathlib import Path
import re
import subprocess

_DESKTOP_PATH = re.compile(
    r"\\WindowsApps\\(OpenAI\.Codex)_\d+(?:\.\d+){3}_(?:x64|arm64|x86)__"
    r"([a-z0-9]+)\\app\\ChatGPT\.exe$", re.IGNORECASE
)
_CODEX_NAMES = (
    "codex.exe",
    "codex-x86_64-pc-windows-msvc.exe",
    "codex-aarch64-pc-windows-msvc.exe",
    "codex-app-server.exe",
    "codex-app-server-daemon.exe",
    "codex-code-mode-host.exe",
    "codex-computer-use-swift.exe",
    "extension-host.exe",
    "node_repl.exe",
)

def _command_line(text: str) -> list[str]:
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    shell.CommandLineToArgvW.argtypes = (wt.LPCWSTR, ctypes.POINTER(ctypes.c_int))
    shell.CommandLineToArgvW.restype = ctypes.POINTER(wt.LPWSTR)
    kernel.LocalFree.argtypes = (wt.HLOCAL,)
    kernel.LocalFree.restype = wt.HLOCAL
    length = ctypes.c_int()
    result = shell.CommandLineToArgvW(text, ctypes.byref(length))
    if not result:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return [result[index] for index in range(length.value)]
    finally:
        kernel.LocalFree(result)


def _creation_timestamp(kernel, handle) -> int:
    create, exit_, cpu_kernel, cpu_user = (wt.FILETIME() for _ in range(4))
    if not kernel.GetProcessTimes(handle, ctypes.byref(create), ctypes.byref(exit_),
                                  ctypes.byref(cpu_kernel), ctypes.byref(cpu_user)):
        raise ctypes.WinError(ctypes.get_last_error())
    return (create.dwHighDateTime << 32) + create.dwLowDateTime


def _same_owner(pid: int, observed_creation: int) -> bool | None:
    """Compare the process token SID to this process token without elevation."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
    kernel.OpenProcess.restype = wt.HANDLE
    kernel.GetCurrentProcess.restype = wt.HANDLE
    kernel.GetProcessTimes.argtypes = (wt.HANDLE,) + (ctypes.POINTER(wt.FILETIME),) * 4
    kernel.GetProcessTimes.restype = wt.BOOL
    kernel.CloseHandle.argtypes = (wt.HANDLE,)
    kernel.CloseHandle.restype = wt.BOOL
    advapi.OpenProcessToken.argtypes = (wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE))
    advapi.OpenProcessToken.restype = wt.BOOL
    advapi.GetTokenInformation.argtypes = (wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD,
                                            ctypes.POINTER(wt.DWORD))
    advapi.GetTokenInformation.restype = wt.BOOL
    advapi.EqualSid.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
    advapi.EqualSid.restype = wt.BOOL

    handle = kernel.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
    if not handle:
        if ctypes.get_last_error() == 87:  # The candidate exited.
            return False
        return None

    def user_token(process):
        token = wt.HANDLE()
        if not advapi.OpenProcessToken(process, 0x0008, ctypes.byref(token)):  # TOKEN_QUERY
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            size = wt.DWORD()
            advapi.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))  # TokenUser
            if not size.value:
                raise ctypes.WinError(ctypes.get_last_error())
            buffer = ctypes.create_string_buffer(size.value)
            if not advapi.GetTokenInformation(token, 1, buffer, size.value, ctypes.byref(size)):
                raise ctypes.WinError(ctypes.get_last_error())
            return buffer
        finally:
            kernel.CloseHandle(token)

    try:
        if abs(_creation_timestamp(kernel, handle) - observed_creation) > 9:
            return None
        current = user_token(kernel.GetCurrentProcess())
        other = user_token(handle)
        # TOKEN_USER begins with a pointer into the token-information buffer.
        return bool(advapi.EqualSid(ctypes.c_void_p.from_buffer(current), ctypes.c_void_p.from_buffer(other)))
    except OSError:
        return None
    finally:
        kernel.CloseHandle(handle)


def _read_processes() -> list[dict]:
    # CIM supplies command lines through the local pipe. Keep raw
    # command lines internal because a caller may have put secrets in CLI flags.
    filters = " OR ".join(f"Name='{name}'" for name in ("ChatGPT.exe", *_CODEX_NAMES))
    script = f"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$rows = @(
    Get-CimInstance Win32_Process -Filter "{filters}" | ForEach-Object {{
        [pscustomobject] @{{
            pid = [int]$_.ProcessId
            parent = [int]$_.ParentProcessId
            name = $_.Name
            image = $_.ExecutablePath
            line = $_.CommandLine
            creation = if ($_.CreationDate) {{ $_.CreationDate.ToUniversalTime().ToFileTimeUtc() }} else {{ $null }}
        }}
    }}
)
ConvertTo-Json -InputObject $rows -Compress
"""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    shell = system_root / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    result = subprocess.run([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                            capture_output=True, timeout=15, creationflags=subprocess.CREATE_NO_WINDOW,
                            check=True, encoding="utf-8")
    rows = json.loads(result.stdout)
    if not isinstance(rows, list):
        raise ValueError("Unexpected process enumeration")
    return rows


def _switches(argv: list[str], long: str, short: str = "") -> list[str]:
    values = []
    remaining = iter(argv[1:])
    for token in remaining:
        if token == "--":
            break
        if token.lower() == long or (short and token == short):
            values.append(next(remaining, ""))
        elif token.lower().startswith(long + "="):
            values.append(token[len(long) + 1:])
        elif short and token.startswith(short) and not token.startswith("--"):
            values.append(token[len(short):].removeprefix("="))
    return values



def _package_family(pid, observed_creation):
    """Use Windows package identity, not merely an executable path. None=unknown."""
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.OpenProcess.argtypes=(wt.DWORD,wt.BOOL,wt.DWORD)
    k.OpenProcess.restype=wt.HANDLE
    k.CloseHandle.argtypes=(wt.HANDLE,)
    k.CloseHandle.restype=wt.BOOL
    k.GetProcessTimes.argtypes=(wt.HANDLE,)+(ctypes.POINTER(wt.FILETIME),)*4
    k.GetProcessTimes.restype=wt.BOOL
    k.GetPackageFamilyName.argtypes=(wt.HANDLE,ctypes.POINTER(ctypes.c_uint32),wt.LPWSTR)
    k.GetPackageFamilyName.restype=wt.LONG
    handle=k.OpenProcess(0x1000,False,pid)
    if not handle: return None
    try:
        if abs(_creation_timestamp(k,handle)-observed_creation)>9: return None
        size=ctypes.c_uint32()
        code=k.GetPackageFamilyName(handle,ctypes.byref(size),None)
        if code==15700: return ''  # APPMODEL_ERROR_NO_PACKAGE
        if code!=122 or not 1<=size.value<=256: return None  # ERROR_INSUFFICIENT_BUFFER
        buf=ctypes.create_unicode_buffer(size.value)
        if k.GetPackageFamilyName(handle,ctypes.byref(size),buf)!=0: return None
        return buf.value
    except OSError:
        return None
    finally:
        k.CloseHandle(handle)
