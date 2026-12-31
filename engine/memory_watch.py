"""Interactive foreground memory watch. Q exits; A toggles automatic trimming.
No scheduled task, background service, files of samples, or automatic restart.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import time
import shutil

from . import memory
from .common import SafeError, profiles_from_registry, safe
from .registry import legacy_guard, manager_lock


def label(value):
    return ''.join(ch if 32 <= ord(ch) < 127 else '?' for ch in str(value))[:22]


def state_label(state):
    return {'running': 'Window open', 'background': 'Background',
            'absent': 'No desktop'}.get(state, 'Unknown')


def sample_lines(profiles, snapshot, tracker, auto, last_action, width=80):
    width = max(34, width)
    compact = width < 79
    lines = ['', 'CODEX MEMORY WATCH', '-' * min(74, width - 2),
             f"Auto Boost: {'ON' if auto else 'OFF'}   |   Sample: {time.strftime('%H:%M:%S', time.localtime(snapshot['time']))}"]
    system = snapshot['system']
    lines.append(f"System RAM: {system['pressure']}% used   |   Available: {system['available']//memory.MIB:,} MiB")
    lines.append('')
    if not compact:
        lines.append(f"{'PROFILE':22} {'DESKTOP':12} {'RAM MiB':>10} {'COMMIT':>10}  TREND")
    names = {p.id: label(p.name) for p in profiles}
    for row in snapshot['profiles']:
        status = 'helper' if row.get('cleanup_only') else state_label(row['state'])
        ram = f"{row.get('ram', row['working'])//memory.MIB:,}" + ('*' if row['partial'] else '') if row['measured'] else '--'
        private = f"{row['private']//memory.MIB:,}" + ('*' if row['partial'] else '') if row['measured'] else '--'
        trend = tracker.trend(row['id'])
        name = names.get(row['id'], 'Unknown profile')
        if compact:
            lines.extend([f"{name} | {status}", f"  RAM: {ram} MiB   Commit: {private} MiB", f"  Trend: {trend}"])
        else:
            lines.append(f"{name:22} {status:12} {ram:>10} {private:>10}  {trend}")
    lines.extend(['', '* Partial estimate   -- Not measured',
                  ('RAM excludes shared pages.' if snapshot.get('ram_kind') == 'private_ws'
                   else 'Working set includes shared pages.'),
                  'Auto Boost: background only, RAM >= 85%, desktop RAM >= 512 MiB,',
                  'low observed CPU, 5 min cooldown. No automatic exit or restart.',
                  last_action])
    return lines


def run(root, native_home):
    if os.name != 'nt':
        raise SafeError('Memory Watch requires an interactive Windows console.')
    import msvcrt
    tracker = memory.WatchTracker()
    auto = False
    last_action = 'Auto Boost starts OFF. No process will be closed automatically.'
    refresh = True
    deadline = 0.0
    while True:
        if refresh or time.monotonic() >= deadline:
            refresh = False
            try:
                profiles = profiles_from_registry(root, native_home)
                snapshot = memory.report(profiles)
                tracker.observe(snapshot)
                if auto:
                    options = tracker.eligible(snapshot)
                    if options:
                        # At most one profile per sample. Renew observations before any next trim.
                        candidate = options[0]
                        key = candidate['id']
                        tracker.cooldowns[key] = snapshot['time']
                        try:
                            with manager_lock(safe(root, 'v4')):
                                legacy_guard(root,key)
                                result = memory.boost(profiles_from_registry(root,native_home), key, auto=True, expected=candidate['identity'])
                            last_action = f"Auto Boost: {label(next(p.name for p in profiles if p.id == key))}: {result['trimmed']} process(es), {result['before']//memory.MIB} -> {result['after']//memory.MIB} MiB immediately."
                        except (OSError, SafeError, ValueError) as exc:
                            last_action = 'Auto Boost skipped: ' + str(exc)[:155]
                print('\n'.join(sample_lines(profiles, snapshot, tracker, auto, last_action,
                                             shutil.get_terminal_size((80, 24)).columns)))
            except (OSError, SafeError, ValueError, KeyError) as exc:
                print('Memory Watch sample unavailable: ' + str(exc)[:180])
            deadline = time.monotonic() + memory.INTERVAL
            print('\n[A] Toggle Auto Boost   [R] Resample   [Q] Back (press key directly)', flush=True)
        if msvcrt.kbhit():
            key = msvcrt.getwch().lower()
            if key == 'q' or key == '\x03':
                return
            if key == 'a':
                auto = not auto
                last_action = 'Auto Boost enabled for this Watch session.' if auto else 'Auto Boost disabled.'
                refresh = True
            elif key == 'r':
                refresh = True
            elif key in ('\x00','\xe0') and msvcrt.kbhit():
                msvcrt.getwch()
        time.sleep(.25)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--native-home', required=True, type=Path)
    args = parser.parse_args()
    try:
        run(args.root.absolute(), args.native_home.absolute())
    except KeyboardInterrupt:
        return 0
    except (OSError, SafeError, ValueError) as exc:
        print('Memory Watch: ' + str(exc)[:180])
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
