"""Narrow JSON bridge: registration, desktop process metadata and memory only."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from . import memory, registry, stop
from .common import SafeError, profiles_from_registry, safe


def parser():
    p=argparse.ArgumentParser(prog='Codex Profile Manager Public')
    p.add_argument('--root',required=True,type=Path)
    p.add_argument('--native-home',required=True,type=Path)
    sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('init','profiles','memory-report'):
        sub.add_parser(cmd)
    for cmd in ('launchable','manageable','desktop-roots','memory-boost','stop-background','remove-profile','rename-profile'):
        parser=sub.add_parser(cmd)
        parser.add_argument('--profile',required=True)
        if cmd=='rename-profile': parser.add_argument('--name',required=True)
        if cmd=='stop-background': parser.add_argument('--expected',required=True)
    add=sub.add_parser('add-profile')
    add.add_argument('--name',required=True)
    add.add_argument('--file-storage',action='store_true')
    return p


def execute(args):
    root=args.root.absolute(); native=args.native_home.absolute(); cmd=args.command
    if cmd=='init': return registry.initialize(root,native)
    if cmd=='profiles': return registry.list_public(root,native)
    if cmd=='add-profile': return registry.add(root,native,args.name,args.file_storage)
    if cmd=='rename-profile': return registry.rename(root,native,args.profile,args.name)
    if cmd=='remove-profile': return registry.remove(root,native,args.profile)
    if cmd in ('launchable','manageable'): return registry.guard(root,native,args.profile,launch=cmd=='launchable')
    profiles=profiles_from_registry(root,native)
    if cmd=='memory-report': return memory.report(profiles)
    if cmd=='desktop-roots': return memory.desktop_roots(profiles,args.profile)
    if cmd in ('memory-boost','stop-background'):
        with registry.manager_lock(safe(root,'v4')):
            registry.legacy_guard(root,args.profile)
            # Refresh the registry after taking the lock.
            profiles = profiles_from_registry(root,native)
            if cmd == 'stop-background':
                return stop.background(profiles, args.profile, args.expected)
            return memory.boost(profiles,args.profile)
    raise SafeError('Unsupported command.')


def main(argv=None):
    try:
        args=parser().parse_args(argv)
        result=execute(args)
        print(json.dumps({'ok':True,'data':result},ensure_ascii=True))
        return 0
    except SafeError as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=True))
    except (OSError,ValueError,TypeError,KeyError):
        # Avoid dumping paths, process arguments, or registry contents on failure.
        print(json.dumps({'ok':False,'error':'Local operation unavailable. Check permissions, registry, and Windows process state.'}))
    return 1

if __name__=='__main__':
    raise SystemExit(main())
