"""Synthetic status stores and timers. No live profiles or Windows actions."""
from contextlib import closing, nullcontext
from pathlib import Path
import sqlite3
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from engine import activity, cli, memory, policy, registry, stop, supervisor
from engine.common import SafeError


def sample(state='background', **changes):
    return dict(dict(id='sample', root_identity='desktop', identity='group', partial=False,
                     roots=1, cpu=0, state=state), **changes)


class TimerTests(unittest.TestCase):
    def setUp(self):
        self.t=supervisor.Timers()
        self.t.observe(sample('running'), {}, 'unknown', 0)

    def test_idle_deadline_starts_after_last_visible_window(self):
        self.assertEqual(self.t.observe(sample(),{},'idle',1),(60,'waiting'))
        for tick in range(6,61,5):
            self.assertGreater(self.t.observe(sample(),{},'idle',tick)[0],0)
        self.assertEqual(self.t.observe(sample(),{},'idle',61),(0,''))

    def test_reopening_at_59_seconds_cancels(self):
        for tick in range(1,60,5):
            self.t.observe(sample(),{},'idle',tick)
        self.assertEqual(self.t.observe(sample('running'),{},'idle',60),(None,''))
        self.assertEqual(self.t.observe(sample(),{},'idle',61)[0],60)

    def test_busy_or_unverified_pauses_and_warns_once(self):
        for state in ('busy','unknown'):
            self.t.observe(sample(),{},'idle',0)
            self.assertEqual(self.t.observe(sample(),{},state,1),(None,state))
            self.assertEqual(self.t.observe(sample(),{},state,80),(None,''))
            self.assertEqual(self.t.observe(sample(),{},'idle',81),(60,'waiting'))

    def test_unrelated_or_unseen_background_is_ignored(self):
        self.assertEqual(supervisor.Timers().observe(sample(),{},'idle',0),(None,''))
        self.assertEqual(self.t.observe(sample(root_identity='replacement'),{},'idle',1),(None,''))

    def test_helper_changes_preserve_deadline_but_gaps_and_cpu_still_block(self):
        self.t.observe(sample(),{},'idle',1)
        self.assertEqual(self.t.observe(sample(identity='different'),{},'idle',14),(47,''))
        self.assertEqual(self.t.observe(sample(identity='different'),{},'idle',99)[0],60)
        self.assertEqual(self.t.observe(sample(identity='different',cpu=6),{},'idle',104),(None,'busy'))

    def test_changing_helpers_do_not_restart_the_minute_or_bypass_recheck(self):
        self.assertEqual(self.t.observe(sample(),{},'idle',1),(60,'waiting'))
        for tick in range(8,60,7):
            self.assertEqual(self.t.observe(sample(identity=str(tick)),{},'idle',tick),(61-tick,''))
        # Two changes right at expiry used to add two new one-minute waits.
        self.assertEqual(self.t.observe(sample(identity='a'),{},'idle',61),(2,''))
        self.assertEqual(self.t.observe(sample(identity='b'),{},'idle',63),(2,''))
        self.assertEqual(self.t.observe(sample(identity='b'),{},'idle',64),(1,''))
        self.assertEqual(self.t.observe(sample(identity='b'),{},'idle',65),(0,''))

    def test_busy_or_reopened_during_recheck_cancels_the_stop(self):
        for tick in range(1,61,6):
            self.t.observe(sample(),{},'idle',tick)
        self.assertEqual(self.t.observe(sample(identity='a'),{},'idle',61),(2,''))
        self.assertEqual(self.t.observe(sample(identity='a'),{},'busy',63),(None,'busy'))
        self.assertEqual(self.t.observe(sample(identity='a'),{},'idle',64),(60,'waiting'))
        self.assertEqual(self.t.observe(sample('running'),{},'idle',65),(None,''))
        self.assertEqual(self.t.observe(sample(),{},'idle',66),(60,'waiting'))

    def test_partial_or_ambiguous_never_stops(self):
        for item in (sample(partial=True),sample(roots=2),sample('unknown'),sample('absent',roots=0)):
            self.assertEqual(self.t.observe(item,{},'idle',100),(None,''))

    def test_incomplete_sample_needs_fresh_grace_and_same_root(self):
        self.t.observe(sample(),{},'idle',1)
        self.assertEqual(self.t.observe(sample(partial=True),{},'idle',8),(None,''))
        self.assertEqual(self.t.observe(sample(),{},'idle',9),(60,'waiting'))
        self.t.observe(sample('unknown'),{},'idle',10)
        self.assertEqual(self.t.observe(sample(root_identity='new'),{},'idle',11),(None,''))

    def test_returned_background_desktop_requires_second_idle_sample(self):
        lock={'stopped':True,'at':2}
        self.assertEqual(self.t.observe(sample(),lock,'idle',3),(10,'return'))
        self.assertEqual(self.t.observe(sample(),lock,'idle',10)[0],3)
        self.assertEqual(self.t.observe(sample(),lock,'idle',13)[0],0)
        self.assertEqual(self.t.observe(sample(),lock,'busy',14),(None,'busy'))
        self.assertEqual(self.t.observe(sample(),lock,'idle',16)[0],60)

    def test_explicit_open_cancels_return_stop(self):
        self.t.observe(sample(),{'stopped':True,'at':2},'idle',3)
        self.assertEqual(self.t.observe(sample(),{'stopped':False,'at':9},'idle',13),(None,''))


class PolicyTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()/'manager'
        self.native=self.root.parent/'native'
        registry.initialize(self.root,self.native)
        self.key=registry.add(self.root,self.native,'Example',True)['Id']
        self.entry=registry.lookup(self.root,self.native,self.key)
        self.sql('thread_history_1','CREATE TABLE thread_turns(thread_id TEXT,rollout_ordinal INT,status TEXT,completed_at INT)')
        self.sql('queue_1','CREATE TABLE queued_items(id INT)')
        self.sql('goals_1','CREATE TABLE thread_goals(status TEXT)')
        policy.configure(self.root,True,'en')
        self.settings=policy.load(self.root)

    def sql(self,name,q):
        with closing(sqlite3.connect(self.entry.path/(name+'.sqlite'))) as cx:
            cx.execute(q)
            cx.commit()

    def test_superseded_in_progress_only_ignored_within_same_thread(self):
        self.sql('thread_history_1',"INSERT INTO thread_turns VALUES ('a',1,'inProgress',NULL),('b',2,'completed',10)")
        self.assertEqual(activity.check(self.entry),'busy')
        self.sql('thread_history_1',"INSERT INTO thread_turns VALUES ('a',2,'completed',12)")
        self.assertEqual(activity.check(self.entry),'idle')

    def test_default_install_does_not_enable_watcher(self):
        self.assertFalse(policy.load(self.root.parent/'fresh')['enabled'])

    def test_two_desktops_wait_for_idle_then_stop_only_closed_group(self):
        events = []
        monitor = supervisor.Monitor(self.root, self.native,
                                     lambda label, kind, key, *rest: events.append((label, kind, key)),
                                     allowed=lambda: True)
        rows = [sample('running', id='native', root_identity='other', identity='other-group'),
                sample('running', id=self.key)]
        members = {'native': [SimpleNamespace(pid=11)], self.key: [SimpleNamespace(pid=22)]}
        self.sql('thread_history_1', "INSERT INTO thread_turns VALUES ('a',1,'inProgress',NULL)")

        def scan(tick):
            return monitor.scan(policy.load(self.root), now=tick)

        def simulate_exit(profiles, key, expected, before_exit):
            self.assertEqual((key, expected), (self.key, 'group'))
            before_exit()

        with patch.object(memory, '_collect', return_value=(None, members, {'profiles': rows})), \
                patch.object(supervisor, 'mutex', return_value=nullcontext(True)), \
                patch.object(stop, 'background', side_effect=simulate_exit) as end:
            self.assertFalse(scan(0))
            rows[1]['state'] = 'background'
            for tick in range(1, 80, 7):
                self.assertFalse(scan(tick))
            self.assertEqual(events, [('Example', 'busy', self.key)])
            self.sql('thread_history_1', "UPDATE thread_turns SET status='completed',completed_at=100")
            for tick in range(80, 140, 5):
                self.assertEqual(set(scan(tick)), {self.key})
            end.assert_not_called()
            self.assertFalse(scan(140))
            end.assert_called_once()
            self.assertTrue(policy.stopped(self.root, self.key))
            self.assertFalse(policy.stopped(self.root, 'native'))
            self.assertEqual(events, [('Example', s, self.key) for s in ('busy', 'waiting')])
            self.assertNotIn(self.key, monitor.background)
            # Simulate the stopped registration returning in the background.
            rows[1]['root_identity'] = 'replacement'
            self.assertIn(self.key, scan(145))
            self.assertIn(self.key, scan(153))
            self.assertFalse(scan(155))
            self.assertEqual(end.call_count, 2)
            self.assertEqual(events[2:], [('Example', 'return', self.key)])
            rows[1]['state'] = 'running'
            for tick in (156, 216, 275):
                self.assertFalse(scan(tick))
            self.assertEqual(end.call_count, 2)

    def test_queue_and_goals_block(self):
        self.sql('queue_1','INSERT INTO queued_items VALUES(1)')
        self.assertEqual(activity.check(self.entry),'busy')
        self.sql('queue_1','DELETE FROM queued_items')
        self.sql('goals_1',"INSERT INTO thread_goals VALUES('active')")
        self.assertEqual(activity.check(self.entry),'busy')

    def test_missing_database_does_not_create_one(self):
        db=self.entry.path/'queue_1.sqlite'
        db.unlink()
        self.assertEqual(activity.check(self.entry),'unknown')
        self.assertFalse(db.exists())

    def test_invalid_status_and_new_completion_do_not_allow_stop(self):
        self.sql('thread_history_1',"INSERT INTO thread_turns VALUES ('a',1,'new_state',NULL)")
        self.assertEqual(activity.check(self.entry),'unknown')
        self.sql('thread_history_1',f"INSERT INTO thread_turns VALUES ('a',2,'completed',{int(time.time())})")
        self.assertEqual(activity.check(self.entry),'busy')

    def test_linked_redirect_or_bad_schema_suspends(self):
        with patch.dict('os.environ',{'CODEX_SQLITE_HOME':'elsewhere'}):
            self.assertEqual(activity.check(self.entry),'unknown')
        config=self.entry.path/'config.toml'
        config.write_text('sqlite_home="elsewhere"')
        self.assertEqual(activity.check(self.entry),'unknown')
        config.write_text('')
        self.sql('queue_1','DROP TABLE queued_items')
        self.assertEqual(activity.check(self.entry),'unknown')

    def test_remember_stop_after_rename_and_require_explicit_reopen(self):
        policy.record(self.root,self.key,True,'manual')
        registry.rename(self.root,self.native,self.key,'Renamed')
        with self.assertRaises(SafeError):
            registry.guard(self.root,self.native,self.key,launch=True)
        self.assertTrue(policy.stopped(self.root,self.key))
        with patch.dict('os.environ',{'OPENAI_API_KEY':'','CODEX_API_KEY':'','CODEX_SQLITE_HOME':''}):
            registry.guard(self.root,self.native,self.key,launch=True,confirmed=True)
        self.assertFalse(policy.stopped(self.root,self.key))

    def attempt(self,allowed=lambda:True):
        with patch.object(supervisor,'mutex',return_value=nullcontext(True)):
            supervisor.stop_if_idle(self.root,self.native,self.key,'fingerprint',self.settings,allowed)

    def test_late_busy_status_refuses_before_exit(self):
        def simulate(*args,before_exit):
            self.sql('thread_history_1',"INSERT INTO thread_turns VALUES ('a',1,'inProgress',NULL)")
            before_exit()
            self.fail('Late activity did not veto the exit')
        with patch.object(stop,'background',side_effect=simulate), self.assertRaises(SafeError):
            self.attempt()
        self.assertFalse(policy.stopped(self.root,self.key))

    def test_disabled_or_locked_or_launching_never_exits(self):
        with patch.object(stop,'background') as end:
            with self.assertRaises(SafeError):
                self.attempt(lambda:False)
            with patch.object(supervisor,'mutex',return_value=nullcontext(False)),self.assertRaises(SafeError):
                supervisor.stop_if_idle(self.root,self.native,self.key,'fingerprint',self.settings)
            policy.configure(self.root,False,'en')
            with self.assertRaises(SafeError): self.attempt()
            end.assert_not_called()

    def test_changed_open_event_blocks_a_stale_timer(self):
        policy.record(self.root,self.key,False,'open')
        with patch.object(stop,'background') as end,self.assertRaises(SafeError):
            self.attempt()
        end.assert_not_called()

    def test_success_or_failure_only_records_a_confirmed_exit(self):
        with patch.object(stop,'background',side_effect=SafeError('refused')),self.assertRaises(SafeError):
            self.attempt()
        self.assertFalse(policy.stopped(self.root,self.key))
        with patch.object(stop,'background',return_value={'exited':1}):
            self.attempt()
        self.assertTrue(policy.stopped(self.root,self.key))

    def test_manual_confirmation_does_not_cover_new_task(self):
        args=cli.parser().parse_args(['--root',str(self.root),'--native-home',str(self.native),
                                      'stop-background','--profile',self.key,'--expected','fingerprint'])
        self.sql('queue_1','INSERT INTO queued_items VALUES(1)')
        def simulate(*items,before_exit):
            before_exit()
            return {'exited':1}
        with patch.object(stop,'background',side_effect=simulate):
            with self.assertRaises(SafeError): cli.execute(args)
            self.assertFalse(policy.stopped(self.root,self.key))
            args.acknowledge='busy'
            self.assertEqual(cli.execute(args),{'exited':1})
            self.assertTrue(policy.stopped(self.root,self.key))
