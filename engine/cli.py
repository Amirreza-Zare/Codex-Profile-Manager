"""Narrow JSON bridge: registration, desktop process metadata and memory only."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from . import activity, memory, policy, registry, stop
from .common import SafeError, profiles_from_registry, safe


def parser():
    p=argparse.ArgumentParser(prog='Codex Profile Manager Public')
    p.add_argument('--root',required=True,type=Path)
    p.add_argument('--native-home',required=True,type=Path)
    sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('init','profiles','memory-report'):
        sub.add_parser(cmd)
    option = sub.add_parser('auto-stop')
    option.add_argument('--mode',choices=('on','off'),required=True)
    option.add_argument('--language',choices=('en','fa'),default='en')
    for cmd in ('launchable','smart-opened','manageable','desktop-roots','memory-boost','stop-background','remove-profile','rename-profile','profile-status'):
        parser=sub.add_parser(cmd)
        parser.add_argument('--profile',required=True)
        if cmd=='rename-profile': parser.add_argument('--name',required=True)
        if cmd=='launchable':
            mode = parser.add_mutually_exclusive_group()
            mode.add_argument('--confirm-open',action='store_true')
            mode.add_argument('--smart',action='store_true')
        if cmd=='stop-background':
            parser.add_argument('--expected',required=True)
            parser.add_argument('--acknowledge',choices=('idle','busy','unknown'),default='idle')
    add=sub.add_parser('add-profile')
    add.add_argument('--name',required=True)
    add.add_argument('--file-storage',action='store_true')
    return p


def execute(args):
    root=args.root.absolute(); native=args.native_home.absolute(); cmd=args.command
    if cmd=='init':
        entries = registry.initialize(root,native)
        policy.ensure_watcher(root,native)
        return entries
    if cmd=='auto-stop':
        with registry.manager_lock(safe(root,'v4')):
            policy.configure(root,args.mode=='on',args.language)
        policy.ensure_watcher(root,native)
        return {'enabled':args.mode=='on'}
    if cmd=='profile-status':
        entry = registry.lookup(root,native,args.profile)
        return {'stopped':policy.stopped(root,args.profile), 'activity':activity.check(entry),
                'system':memory.launch_memory()}
    if cmd=='profiles': return registry.list_public(root,native)
    if cmd=='add-profile': return registry.add(root,native,args.name,args.file_storage)
    if cmd=='rename-profile': return registry.rename(root,native,args.profile,args.name)
    if cmd=='remove-profile': return registry.remove(root,native,args.profile)
    if cmd=='smart-opened': return registry.smart_opened(root,native,args.profile)
    if cmd in ('launchable','manageable'):
        return registry.guard(root,native,args.profile,launch=cmd=='launchable',
                              confirmed=getattr(args,'confirm_open',False),smart=getattr(args,'smart',False))
    profiles=profiles_from_registry(root,native)
    if cmd=='memory-report': return policy.decorate(root,profiles,memory.report(profiles))
    if cmd=='desktop-roots': return memory.desktop_roots(profiles,args.profile)
    if cmd in ('memory-boost','stop-background'):
        with registry.manager_lock(safe(root,'v4')):
            registry.legacy_guard(root,args.profile)
            # Refresh the registry after taking the lock.
            profiles = profiles_from_registry(root,native)
            if cmd == 'stop-background':
                entry = registry.lookup(root,native,args.profile)
                def check_activity():
                    state = activity.check(entry)
                    if state != 'idle' and state != args.acknowledge:
                        raise SafeError('A task started or activity is uncertain. Refresh and review before stopping.')
                result = stop.background(profiles,args.profile,args.expected,before_exit=check_activity)
                if not result.get('cleanup_only'):
                    policy.record(root,args.profile,True,'manual')
                return result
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
