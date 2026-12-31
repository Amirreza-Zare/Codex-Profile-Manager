import ctypes
import subprocess
import unittest
from pathlib import PureWindowsPath
from unittest.mock import patch
from types import SimpleNamespace

from engine import memory, memory_watch
from engine.common import SafeError

EXE = r'C:\Program Files\WindowsApps\OpenAI.Codex_26.1.2.3_x64__example\app\ChatGPT.exe'
CLI = r'C:\Program Files\WindowsApps\OpenAI.Codex_26.1.2.3_x64__example\app\resources\codex.exe'
DIR2 = r'C:\Profiles Space\two\user-data'
DIR3 = r'C:\Profiles Space\three\user-data'
MIB = memory.MIB


def row(pid, parent, *args, name='ChatGPT.exe', image=EXE, creation=None):
    return {'pid': pid, 'parent': parent, 'creation': creation if creation is not None else pid*10,
            'name': name, 'image': image, 'argv': [image, *args]}


def profile(key, directory=None):
    return SimpleNamespace(id=key, mode='Isolated' if directory else 'Native', user_data=PureWindowsPath(directory) if directory else None)


def snapshot(time, *, private=600*MIB, working=700*MIB, cpu=1, identity='same', state='background', pressure=90, partial=False):
    return {'time': time, 'system': {'pressure': pressure}, 'profiles': [{'id': 'two', 'private': private,
            'working': working, 'desktop_working': working, 'state': state, 'identity': identity,
            'partial': partial, 'roots': 1, 'cpu': cpu}]}


class MemoryAttributionTests(unittest.TestCase):
    def setUp(self):
        self.profiles = [profile('native'), profile('two', DIR2), profile('three', DIR3)]

    def test_commit_and_physical_warnings_are_independent(self):
        state = dict(total=12124*MIB, available=4200*MIB, commit_limit=16220*MIB, commit_free=8000*MIB)
        self.assertEqual(memory.memory_warning(state), '')
        self.assertEqual(memory.memory_warning(dict(state, available=1500*MIB)), 'ram')
        self.assertEqual(memory.memory_warning(dict(state, commit_free=248*MIB)), 'commit')
        self.assertEqual(memory.memory_warning(dict(state, available=638*MIB, commit_free=248*MIB)), 'both')
        self.assertEqual(memory.memory_warning(dict(total=4096*MIB, available=1200*MIB)), '')
        self.assertEqual(memory.memory_warning(dict(total=4096*MIB, available=650*MIB)), 'ram')

    def test_only_verified_detached_handler_and_exact_profile_paths(self):
        def handler(pid, directory=DIR2, db=DIR2, kind='crashpad-handler'):
            return dict(row(pid, 31, '--type='+kind, '--user-data-dir='+directory,
                            '--database='+db+r'\Crashpad'), detached=True)
        rows = [row(200, 1, '--user-data-dir='+DIR3), handler(100), handler(101, db=DIR3),
                handler(102, kind='renderer'), dict(handler(103),detached=False),
                row(104, 100, '--type=utility'), dict(handler(105), parent=200),
                handler(106, directory=r'C:\Other')]
        groups = memory.assign_members(self.profiles,rows)
        self.assertEqual([m.pid for m in groups['two']], [100])
        self.assertTrue(groups['two'][0].detached)
        self.assertFalse(groups['two'][0].trimmable)
        self.assertEqual([m.pid for m in groups['three']], [200])
        self.assertFalse(groups['native'])

    def test_lost_parent_and_reused_pid_cannot_transfer_workers(self):
        desktop = row(100,1,'--user-data-dir='+DIR2)
        child = row(110,100,name='codex.exe',image=CLI)
        other = row(200,1,'--user-data-dir='+DIR3)
        for rows in ([desktop,child,other], [child,other],
                     [child,other,row(100,200,'--type=renderer',creation=2100)]):
            groups = memory.assign_members(self.profiles,rows)
            self.assertNotIn(110,[m.pid for m in groups['three']])
            ids=[m.pid for group in groups.values() for m in group]
            self.assertEqual(len(ids),len(set(ids)))

    def test_resident_counter_is_distinct_from_commit_and_legacy_fallback(self):
        def counters(handle, ptr, size):
            info = ptr._obj
            info.WorkingSetSize, info.PrivateUsage = 110, 230
            if size == ctypes.sizeof(memory._CountersEx2):
                info.PrivateWorkingSetSize = 42
            return True
        k=SimpleNamespace(K32GetProcessMemoryInfo=counters)
        self.assertEqual(memory._counters(k,1),(110,230,42))
        k.K32GetProcessMemoryInfo=lambda h,p,n: n==ctypes.sizeof(memory._Counters) and counters(h,p,n)
        self.assertEqual(memory._counters(k,1),(110,230,None))

    def test_all_rows_use_one_ram_metric_and_unassigned_is_separate(self):
        rows = [row(100,1,'--user-data-dir='+DIR2),row(200,1,'--user-data-dir='+DIR3),
                row(300,9,name='codex.exe',image=CLI)]
        def run(second):
            values = [dict(working=120,private=300,resident=n,cpu=0) for n in (50,second)]
            with patch.object(memory,'_kernel'), patch.object(memory,'_rows',return_value=(rows,False)), \
                    patch.object(memory,'_read_member',side_effect=values), patch.object(memory,'_system'), \
                    patch.object(memory,'_visible_order',return_value={}), \
                    patch.object(memory.windows,'_package_family',return_value='OpenAI.Codex_example'):
                return memory.report(self.profiles)
        result=run(0)
        self.assertEqual(result['unassigned'],1)
        self.assertEqual(result['ram_kind'],'private_ws')
        self.assertEqual([r['ram'] for r in result['profiles']],[0,50,0])
        result=run(None)
        self.assertEqual(result['ram_kind'],'working_set')
        self.assertEqual([r['ram'] for r in result['profiles']],[0,120,120])

    def test_isolated_desktop_trees_and_native_renderers(self):
        rows = [row(100, 1), row(101, 100, '--type=renderer', r'--user-data-dir=C:\Native'),
                row(200, 1, '--user-data-dir=' + DIR2), row(201, 200, '--type=gpu-process'),
                row(202, 201, '--type=renderer'), row(203, 200, name='codex.exe', image=CLI),
                row(300, 1, '--user-data-dir', DIR3), row(301, 300, '--type=renderer')]
        groups = memory.assign_members(self.profiles, rows)
        self.assertEqual({key: [m.pid for m in val] for key,val in groups.items()},
                         {'native': [100,101], 'two': [200,201,202,203], 'three': [300,301]})
        self.assertFalse(groups['two'][-1].trimmable)

    def test_excludes_unknown_roots_conflicting_flags_recycled_parents(self):
        rows = [row(200, 1, '--user-data-dir=' + DIR2),
                row(201, 200, '--type=renderer', '--user-data-dir=' + DIR3),
                row(202, 200, '--type=renderer', creation=3),
                row(203, 200, '--user-data-dir=C:\\Other'), row(204, 203, '--type=renderer'),
                row(205, 200, '--type=renderer', image=r'C:\\Other\\ChatGPT.exe'),
                row(206, 1, name='codex.exe', image=CLI),
                row(207, 200, '--type=renderer', '--user-data-dir=' + DIR2, '--user-data-dir=' + DIR3)]
        result = memory.assign_members(self.profiles, rows)
        self.assertEqual([m.pid for m in result['two']], [200])
        self.assertFalse(result['native'])
        self.assertFalse(result['three'])

    def test_rejects_malformed_and_duplicate_root_flags(self):
        result = memory.assign_members(self.profiles, [row(100, 1, '--user-data-dir'), row(200, 1, '--user-data-dir='+DIR2, '--user-data-dir='+DIR3)])
        self.assertTrue(all(not members for members in result.values()))

    def test_root_requires_registered_package_identity(self):
        base={'pid':100,'parent':1,'creation':1000,'name':'ChatGPT.exe','image':EXE,'line':'example command'}
        with patch.object(memory.windows,'_read_processes',return_value=[base]), patch.object(memory,'_session',return_value=1), patch.object(memory.windows,'_same_owner',return_value=True), patch.object(memory.windows,'_command_line',return_value=[EXE]):
            with patch.object(memory.windows,'_package_family',return_value=''):
                self.assertEqual(memory._rows(None),([],False))
            with patch.object(memory.windows,'_package_family',return_value=None):
                self.assertEqual(memory._rows(None),([],True))
            with patch.object(memory.windows,'_package_family',return_value='OpenAI.Codex_example'):
                observed,unknown=memory._rows(None)
                self.assertFalse(unknown)
                self.assertEqual(observed[0]['pid'],100)

    def test_one_transient_cim_failure_uses_only_the_fresh_result(self):
        error = subprocess.CalledProcessError(1, 'query', output='partial')
        with patch.object(memory, '_session', return_value=1), \
                patch.object(memory.windows, '_read_processes', side_effect=[error, []]) as read:
            self.assertEqual(memory._rows(None), ([], False))
            self.assertEqual(read.call_count, 2)

    def test_two_failed_cim_reads_refuse_the_snapshot(self):
        error = subprocess.CalledProcessError(1, 'query')
        with patch.object(memory, '_session', return_value=1), \
                patch.object(memory.windows, '_read_processes', side_effect=error) as read:
            with self.assertRaises(SafeError):
                memory._rows(None)
            self.assertEqual(read.call_count, 2)

    def test_root_visibility_includes_desktop_descendant_and_fails_closed(self):
        rows = [row(100, 1), row(200, 1, '--user-data-dir=' + DIR2), row(201, 200, '--type=renderer')]
        with patch.object(memory,'_kernel',return_value=None), patch.object(memory,'_rows',return_value=(rows,False)), patch.object(memory,'_session',return_value=1):
            with patch.object(memory,'_visible_pids',return_value={201}):
                self.assertTrue(memory.desktop_roots(self.profiles,'two')['processes'][0]['Visible'])
                self.assertFalse(memory.desktop_roots(self.profiles,'native')['processes'][0]['Visible'])
            with patch.object(memory,'_visible_pids',side_effect=OSError):
                with self.assertRaises(SafeError): memory.desktop_roots(self.profiles,'two')

    def test_unrelated_executable_named_codex_not_counted(self):
        rows=[row(200,1,'--user-data-dir='+DIR2),row(201,200,name='codex.exe',image=r'C:\Other\codex.exe')]
        self.assertEqual([m.pid for m in memory.assign_members(self.profiles,rows)['two']],[200])


class MemoryWatchTests(unittest.TestCase):
    def test_auto_requires_pressure_background_stable_idle_and_cooldown(self):
        t = memory.WatchTracker()
        first = snapshot(1000)
        second = snapshot(1060, cpu=1.5)
        t.observe(first)
        self.assertFalse(t.eligible(first))
        t.observe(second)
        self.assertEqual([r['id'] for r in t.eligible(second)], ['two'])
        self.assertFalse(t.eligible(snapshot(1060, pressure=84)))
        self.assertFalse(t.eligible(snapshot(1060, state='running')))
        t.cooldowns['two'] = 1060
        self.assertFalse(t.eligible(second))

    def test_auto_skips_cpu_activity_changed_set_and_partial(self):
        t = memory.WatchTracker()
        t.observe(snapshot(1000, cpu=1))
        active = snapshot(1060, cpu=8)
        t.observe(active)
        self.assertFalse(t.eligible(active))
        changed = snapshot(1120, identity='changed')
        t.observe(changed)
        self.assertFalse(t.eligible(changed))
        partial = snapshot(1180, identity='changed', partial=True)
        t.observe(partial)
        self.assertFalse(t.eligible(partial))

    def test_growth_uses_private_not_working_set(self):
        t = memory.WatchTracker()
        for n in range(11):
            t.observe(snapshot(1000 + n*60, private=(600+n*25)*MIB, working=600*MIB))
        self.assertEqual(t.trend('two'), 'growth suspected')
        t.observe(snapshot(1660, identity='new'))
        self.assertEqual(t.trend('two'), 'collecting')
        t = memory.WatchTracker()
        for n in range(11):
            t.observe(snapshot(1000 + n*60, private=600*MIB, working=(600+n*25)*MIB))
        self.assertEqual(t.trend('two'), 'no trend flagged')

    def test_time_gap_and_rapid_resamples_do_not_fake_trend(self):
        t = memory.WatchTracker()
        for n in range(60):
            t.observe(snapshot(1000+n, private=(600+n*20)*MIB))
        self.assertEqual(t.trend('two'), 'collecting')
        t.observe(snapshot(2000))
        self.assertEqual(len(t.history['two']), 1)


class MemoryWatchPresentationTests(unittest.TestCase):
    def test_state_labels_are_consistent(self):
        for state, expected in [('running','Window open'),('background','Background'),
                                ('absent','No desktop'),('unknown','Unknown')]:
            self.assertEqual(memory_watch.state_label(state), expected)

    def test_wide_and_compact_show_data_and_auto_state(self):
        demo = SimpleNamespace(id='two', name='Example profile')
        snap = dict(snapshot(1000), system={'pressure': 90, 'available': 800*MIB})
        snap['profiles'][0].update(measured=2, partial=True)
        for width, auto in [(100, False), (60, True)]:
            rendered = '\n'.join(memory_watch.sample_lines([demo], snap, memory.WatchTracker(), auto, 'No action', width))
            self.assertIn('Example profile', rendered)
            self.assertIn('Background', rendered)
            self.assertIn('700*', rendered)
            self.assertIn('600*', rendered)
            self.assertIn('Auto Boost: ' + ('ON' if auto else 'OFF'), rendered)
            self.assertNotIn('Traceback', rendered)


class BoosterTests(unittest.TestCase):
    def setUp(self):
        self.root = memory.Member(200, 2000, True, True, EXE)
        self.renderer = memory.Member(201, 2010, False, True, EXE)
        self.worker = memory.Member(202, 2020, False, False, CLI)
        self.other = memory.Member(300, 3000, True, True, EXE)
        self.snapshot = snapshot(1000)
        self.groups = {'two': [self.root,self.renderer,self.worker], 'three':[self.other]}

    def test_manual_trims_only_selected_desktop_and_renderer(self):
        with patch.object(memory,'_collect',return_value=('kernel',self.groups,self.snapshot)), patch.object(memory,'_read_member',return_value={'working':100,'before':200}) as read:
            result = memory.boost([], 'two')
        self.assertEqual([call.args[1] for call in read.call_args_list],[self.root,self.renderer])
        self.assertEqual(result['trimmed'],2)
        self.assertEqual(result['before'],400)
        self.assertEqual(result['after'],200)

    def test_auto_refuses_changed_identity_and_visible_or_low_pressure(self):
        for data, token in [(self.snapshot,'bad'),(snapshot(1000,state='running'),'same'),(snapshot(1000,pressure=70),'same'),(snapshot(1000,partial=True),'same')]:
            with self.subTest(data=data), patch.object(memory,'_collect',return_value=('k',self.groups,data)), patch.object(memory,'_read_member') as read:
                with self.assertRaises(SafeError): memory.boost([], 'two', auto=True, expected=token)
                read.assert_not_called()

    def test_auto_stops_trimming_if_window_reappears(self):
        with patch.object(memory,'_collect',return_value=('k',self.groups,self.snapshot)), patch.object(memory,'_visible_pids',return_value={200}), patch.object(memory,'_read_member') as read:
            result=memory.boost([], 'two', auto=True, expected='same')
        read.assert_not_called()
        self.assertEqual(result['trimmed'],0)


if __name__ == '__main__':
    unittest.main()
