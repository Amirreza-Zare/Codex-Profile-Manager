"""Smart shortcut policy with synthetic profiles only."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from engine import policy, registry, supervisor
from engine.common import SafeError


def row(key, state='absent', rank=None, **extra):
    item = dict(id=key, state=state, roots=int(state != 'absent'), partial=False, window_rank=rank)
    item.update(extra)
    return item


class SmartTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'manager'
        self.native = self.root.parent / 'native'
        self.native.mkdir()
        registry.initialize(self.root, self.native)
        self.b, self.c = (registry.add(self.root, self.native, name, True)['Id']
                          for name in ('Account2', 'Account3'))
        self.all_off = [row('native'), row(self.b), row(self.c)]

    def choose(self, *rows):
        return policy.smart_target(policy.load(self.root), {'profiles': rows or self.all_off})

    def event(self, at, key, reason='manual'):
        with patch('engine.policy.time.time', return_value=at):
            policy.record(self.root, key, reason != 'open', reason)

    def test_initial_and_rename(self):
        self.assertEqual(self.choose(), dict(id='native', reason='initial'))
        self.event(10, 'native')
        self.event(20, self.c, 'automatic')
        self.event(30, self.b)
        registry.rename(self.root, self.native, self.b, 'Renamed')
        self.assertEqual(self.choose(), dict(id=self.b, reason='stopped'))
        self.assertEqual(self.choose(row('native'), row(self.c))['id'], self.c)

    def test_repeated_cleanup_is_not_a_new_visit(self):
        self.event(10, self.b)
        self.event(20, self.c, 'automatic')
        self.event(30, self.b, 'automatic')
        self.event(40, self.b, 'automatic')
        self.assertEqual(self.choose(), dict(id=self.c, reason='stopped'))
        self.event(50, self.b, 'open')
        self.assertEqual(self.choose(), dict(id=self.b, reason='recent'))

    def test_visible_order_overrides_old_launch_and_stop_times_even_without_watcher(self):
        self.event(40, self.c, 'open')
        self.event(50, 'native')
        self.assertFalse(policy.load(self.root)['enabled'])
        for a, b in ((-1, 1), (2, 4), (5, 1)):
            choice = self.choose(row('native'), row(self.b,'running',a), row(self.c,'running',b))
            self.assertEqual(choice, dict(id=self.b if a < b else self.c, reason='window'))

    def test_most_recent_unlocked_background(self):
        self.event(20, self.c, 'open')
        self.event(30, self.b, 'open')
        self.event(50, 'native')
        self.assertEqual(self.choose(*(row(k, 'background') for k in ('native', self.c, self.b))),
                         dict(id=self.b, reason='background'))
        self.assertIsNone(self.choose(row('native','background'),row(self.c)))

    def test_ambiguous_snapshot_never_falls_back_to_native(self):
        self.assertIsNone(self.choose(row(self.b,'background'), row(self.c,'background')))
        for other in (row(self.b, 'unknown'), row(self.b, 'running'), row(self.b, partial=True),
                      row(self.b, 'background', roots=2), row('native')):
            self.assertIsNone(self.choose(row('native'), other))

    def test_existing_monitor_tracks_focus_without_changing_stop_intent(self):
        self.event(10, self.b, 'open')
        self.event(20, self.c, 'open')
        policy.configure(self.root, True, 'en')
        monitor = supervisor.Monitor(self.root, self.native, None)
        monitor.focus_roots = {51:(self.b, 'one'), 52:(self.c, 'two')}
        with patch('engine.memory._visible_order', return_value={51:-1, 52:3}):
            self.assertFalse(monitor.changed())
        settings = policy.load(self.root)
        report = {'profiles':[row(self.b, 'background', root_identity='one'),
                              row(self.c, 'background', root_identity='two')]}
        status = {'focus': monitor.focus}
        self.assertEqual(policy.smart_target(settings, report, status)['id'], self.b)
        self.assertEqual(settings['profiles'][self.b]['at'], 10)
        report['profiles'][0]['root_identity'] = 'replacement'
        self.assertEqual(policy.smart_target(settings, report, status)['id'], self.c)

    @patch.dict('os.environ', {'CODEX_SQLITE_HOME':'', 'OPENAI_API_KEY':'', 'CODEX_API_KEY':''})
    def test_two_phase_launch_revalidates_current_target_and_preserves_stop_on_failure(self):
        self.event(12, self.c)
        self.event(20, self.b)
        home = self.root / 'profiles' / self.b / 'codex-home'
        (home / 'auth.json').write_bytes(b'sentinel')
        (home / 'state_5.sqlite').write_bytes(b'sentinel')
        with patch('engine.memory.report', return_value={'profiles': self.all_off}):
            with self.assertRaises(SafeError):
                registry.guard(self.root, self.native, self.c, launch=True, smart=True)
            with self.assertRaises(SafeError):
                registry.guard(self.root, self.native, self.b, launch=True)
            registry.guard(self.root, self.native, self.b, launch=True, smart=True)
        self.assertTrue(policy.stopped(self.root, self.b))
        for processes in ([], [{'Visible':False}], [{'Visible':True}]*2):
            with patch('engine.memory.desktop_roots', return_value={'processes':processes}):
                with self.assertRaises(SafeError):
                    registry.smart_opened(self.root, self.native, self.b)
            self.assertTrue(policy.stopped(self.root, self.b))
        with patch('engine.memory.desktop_roots', return_value={'processes':[{'Visible':True}]}):
            registry.smart_opened(self.root, self.native, self.b)
        self.assertFalse(policy.stopped(self.root, self.b))
        self.assertTrue(policy.stopped(self.root, self.c))
        for name in ('auth.json','state_5.sqlite'):
            self.assertEqual((home / name).read_bytes(), b'sentinel')
            self.assertFalse((self.native / name).exists())
