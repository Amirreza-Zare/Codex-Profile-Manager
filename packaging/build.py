"""Build the offline Windows x64 setup from explicit, public files only."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'packaging'
FRAMEWORK = Path(os.environ['SystemRoot']) / 'Microsoft.NET/Framework64/v4.0.30319'
PYTHON_SHA256 = '9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38'
PROGRAM = ('Codex-Profile-Manager.ps1 Console-UI.ps1 Desktop-Operations.ps1 Desktop-Strings.ps1 '
           'Desktop.ps1 Desktop.xaml Manager-Core.ps1 Memory-Menu.ps1 Profile-Launch.ps1 ProfileRow.xaml '
           'Public-Menu.ps1 Smart-Shortcuts.ps1 run_manager.py THIRD_PARTY_NOTICES.md').split()
ENGINE = ('__init__.py activity.py cli.py common.py memory.py memory_watch.py policy.py popups.py '
          'registry.py stop.py supervisor.py toasts.py tray.py windows.py Start-Tray.ps1 notification.png').split()
MANAGER, SMART = 'Codex Profile Manager.exe', 'ChatGPT Smart.exe'
SETUP, ZIP = 'Codex-Profile-Manager-Setup.exe', 'Codex-Profile-Manager-Windows.zip'


def run(args, cwd):
    result = subprocess.run(args, cwd=cwd, capture_output=True, timeout=90, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        print((result.stdout + result.stderr).decode(errors='replace'))
        result.check_returncode()
    if result.stderr:
        print(result.stderr.decode(errors='replace'))


def compile_apps(tmp):
    png = (ROOT / 'engine/notification.png').read_bytes()
    w, h = struct.unpack('>II', png[16:24])
    (tmp / 'app.ico').write_bytes(struct.pack('<HHHBBBBHHII', 0, 1, 1, w, h, 0, 0, 1, 32, len(png), 22) + png)
    # csc's default Windows application manifest requests asInvoker, including for Setup.
    csc = [FRAMEWORK / 'csc.exe', '/nologo', '/target:winexe', '/optimize+', '/codepage:65001',
           '/platform:x64', '/win32icon:app.ico']
    for name in (MANAGER, SMART):
        flags = ['/define:SMART'] if name == SMART else []
        run(csc + flags + ['/r:System.Windows.Forms.dll', '/out:' + name, TOOLS / 'Launch.cs'], tmp)
    return csc


def build_payload(tmp, runtime):
    payload = tmp / 'payload.zip'
    with ZipFile(payload, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name in PROGRAM + ['engine/' + file for file in ENGINE]:
            path = ROOT / name
            if path.resolve() != path or not path.is_file():
                raise ValueError('Missing or redirected file: ' + name)
            archive.write(path, name)
        for exe in (MANAGER, SMART):
            archive.write(tmp / exe, exe)
        from io import BytesIO
        with ZipFile(BytesIO(runtime)) as package:
            for name in package.namelist():
                if Path(name).name != name or name in ('.','..'):
                    raise ValueError('Unexpected Python archive structure.')
                archive.writestr('runtime/' + name, package.read(name))
    (tmp / 'digest.txt').write_text(sha256(payload.read_bytes()).hexdigest(), encoding='ascii')
    with ZipFile(payload) as package:
        package.extractall(tmp / 'app')


def smoke_test(tmp):
    app = tmp / 'app'
    home = tmp / 'fixture/native'
    home.mkdir(parents=True)
    python = app / 'runtime/python.exe'
    runner = [python, '-I', '-B', app / 'run_manager.py', '--root', tmp / 'fixture/root', '--native-home', home]
    for args in (['init'], ['add-profile', '--name=Account2', '--file-storage'], ['profiles']):
        result = subprocess.check_output(runner + args, cwd=app, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
        response = json.loads(result)
        if response['ok'] is not True:
            raise RuntimeError('Bundled engine failed to start.')
    if [p['Name'] for p in response['data']] != ['Existing Codex', 'Account2']:
        raise RuntimeError('Unexpected fixture registrations.')
    run([python, '-I', '-B', ROOT / 'run_tests.py'], app)
    ps = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    run([ps, '-NoProfile', '-NonInteractive', '-STA', '-ExecutionPolicy', 'RemoteSigned', '-File',
         app / 'Desktop.ps1', '-Preview', '-NoShow'], app)


def build(tmp, runtime, out):
    if sha256(runtime).hexdigest() != PYTHON_SHA256:
        raise ValueError('Expected the official Python 3.13.17 embeddable package (Windows x64).')
    csc = compile_apps(tmp)
    build_payload(tmp, runtime)
    smoke_test(tmp)
    refs = ['WindowsBase', 'PresentationCore', 'PresentationFramework']
    run(csc + ['/r:' + str(FRAMEWORK / 'WPF' / (lib + '.dll')) for lib in refs] + [
        '/r:System.Xaml.dll', '/r:System.IO.Compression.dll', '/out:' + SETUP,
        '/resource:payload.zip,payload', '/resource:digest.txt,digest',
        '/resource:' + str(TOOLS / 'Setup.xaml') + ',layout',
        '/resource:' + str(ROOT / 'engine/notification.png') + ',logo', TOOLS / 'Setup.cs'], tmp)
    run([tmp / SETUP, '--verify'], tmp)
    with ZipFile(tmp / ZIP, 'w', compression=ZIP_DEFLATED) as archive:
        archive.write(tmp / SETUP, SETUP)
    with ZipFile(tmp / ZIP) as archive:
        if archive.namelist() != [SETUP] or archive.read(SETUP) != (tmp / SETUP).read_bytes():
            raise ValueError('Setup ZIP verification failed.')
    out.mkdir(parents=True, exist_ok=True)
    hashes = []
    for name in (SETUP, ZIP):
        shutil.copyfile(tmp / name, out / name)
        hashes.append(sha256((out / name).read_bytes()).hexdigest() + '  ' + name)
    (out / 'Setup-SHA256SUMS.txt').write_text('\n'.join(hashes) + '\n', encoding='ascii')
    print('Verified offline installer, bundled interpreter, fixture, dashboard, one-file ZIP.')
    print('\n'.join(hashes))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='cpm-build-') as folder:
        build(Path(folder), args.runtime.read_bytes(), args.output.resolve())
