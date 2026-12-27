"""Simulated stop scenarios and one Windows integration test on disposable sleepers."""
import os
import subprocess
import sys
import unittest
from unittest import TestCase
from unittest.mock import Mock, patch

from engine import memory, stop, windows
from engine.common import SafeError
from test_memory import row, profile, DIR2, DIR3, CLI, EXE


class BackgroundStopTests(TestCase):
    def setUp(self):
        self.profiles = [profile('two', DIR2), profile('three', DIR3)]
        self.rows = [row(100, 1, '--user-data-dir='+DIR2),
                     row(101, 100, '--type=renderer'),
                     row(102, 101, name='codex.exe', image=CLI),
                     row(103, 102, name='node_repl.exe', image=CLI.replace('codex.exe', 'node_repl.exe')),
                     row(200, 1, '--user-data-dir='+DIR3), row(201, 200, '--type=gpu-process'),
                     row(300, 1, name='codex.exe', image=CLI)]
        self.other = self.rows[4:]
        self.expected = memory.group_identity(memory.assign_members(self.profiles, self.rows)['two'])
        self.dead = set()
        self.k = Mock()
        self.k.OpenProcess.side_effect = lambda rights, inherit, pid: pid+1000
        self.k.WaitForSingleObject.side_effect = lambda h, ms: 0 if h in self.dead else 258
        self.k.TerminateProcess.side_effect = self.end
        self.mock(memory, '_kernel', return_value=self.k)
        self.mock(memory, '_session', return_value=2)
        self.read = self.mock(memory, '_rows', side_effect=[
            (self.rows, False), (self.rows, False), (self.other, False)])
        self.visible = self.mock(memory, '_visible_pids', return_value={200, 201})
        self.created = self.mock(windows, '_creation_timestamp', side_effect=lambda k, h: (h-1000)*10)
        self.owner = self.mock(windows, '_same_owner', return_value=True)
        self.package = self.mock(windows, '_package_family', return_value='OpenAI.Codex_example')

    def mock(self, module, method, **kwargs):
        p = patch.object(module, method, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def end(self, h, code):
        self.dead.add(h)
        return True

    def run_stop(self):
        return stop.background(self.profiles, 'two', self.expected)

    def rejected(self):
        with self.assertRaises(SafeError):
            self.run_stop()
        self.k.TerminateProcess.assert_not_called()

    def test_scoped_group_and_handles(self):
        self.assertEqual(self.run_stop(), {'exited': 4})
        self.assertEqual([c.args[0] for c in self.k.TerminateProcess.call_args_list], [1100,1103,1102,1101])
        self.assertEqual(self.k.CloseHandle.call_count, 4)

    def test_natural_exit_skips_helpers(self):
        def natural(h, code):
            self.dead.update([1100,1101,1102,1103])
            return True
        self.k.TerminateProcess.side_effect = natural
        self.run_stop()
        self.k.TerminateProcess.assert_called_once_with(1100, 1)

    def test_window_on_helper_after_revalidation(self):
        self.visible.side_effect = [set(), set(), {102}]
        self.rejected()
        self.assertEqual(self.k.CloseHandle.call_count, 4)

    def test_unknown_window_state(self):
        self.visible.side_effect = OSError()
        self.rejected()

    def test_snapshot_changed_during_confirmation(self):
        self.expected = 'old'
        self.rejected()

    def test_new_process_before_stop(self):
        self.read.side_effect = [(self.rows,False),(self.rows+[row(111,100,'--type=gpu-process')],False)]
        self.rejected()

    def test_uncertain_ownership(self):
        self.read.side_effect = [(self.rows, True)]
        self.rejected()

    def test_conflicting_child(self):
        self.rows.append(row(112,100,'--type=renderer','--user-data-dir='+DIR3))
        self.rejected()

    def test_multiple_roots_even_if_confirmed(self):
        self.rows.append(row(150,1,'--user-data-dir='+DIR2))
        self.expected = memory.group_identity(memory.assign_members(self.profiles,self.rows)['two'])
        self.rejected()

    def test_pid_reuse(self):
        self.created.side_effect = [1000,1010,90000]
        self.rejected()

    def test_different_package(self):
        self.package.side_effect = ['OpenAI.Codex_example', 'Other']
        self.rejected()

    def test_owner_changed(self):
        self.owner.return_value = None
        self.rejected()

    def test_access_denied_on_last_handle(self):
        self.k.OpenProcess.side_effect = [1100,1101,1102,None]
        self.rejected()
        self.assertEqual(self.k.CloseHandle.call_count, 3)

    def test_failed_termination_never_reports_success(self):
        self.k.TerminateProcess.side_effect = lambda h,code: False
        with self.assertRaises(SafeError):
            self.run_stop()
        self.k.TerminateProcess.assert_called_once_with(1100,1)

    def test_relaunched_profile_is_not_a_new_target(self):
        self.read.side_effect = [(self.rows,False),(self.rows,False),
                                 (self.other+[row(999,1,'--user-data-dir='+DIR2)],False)]
        with self.assertRaises(SafeError):
            self.run_stop()
        self.assertNotIn(1999,self.dead)


@unittest.skipUnless(os.name == 'nt', 'Windows handle test')
class DisposableProcessTests(TestCase):
    def test_only_disposable_group_exits(self):
        # All three PIDs are our own sleeping test fixtures. Simulate only
        # attribution and package identity. Use real Windows handles and waits.
        k = memory._kernel()
        def sleeper():
            proc = subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(30)'],
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            self.addCleanup(proc.wait, 5)
            self.addCleanup(proc.terminate)
            return proc

        root, helper, independent = sleeper(), sleeper(), sleeper()
        def member(proc, main):
            handle = k.OpenProcess(0x1000, False, proc.pid)
            self.assertTrue(handle)
            try:
                created = windows._creation_timestamp(k, handle)
            finally:
                k.CloseHandle(handle)
            return memory.Member(proc.pid, created, main, main, EXE if main else CLI)

        group = [member(root, True), member(helper, False)]
        with patch.object(stop, '_snapshot', return_value=group), \
                patch.object(windows, '_package_family', return_value='OpenAI.Codex_example'), \
                patch.object(memory, '_rows', return_value=([], False)), \
                patch.object(memory, '_visible_pids', return_value=set()):
            result = stop.background([profile('two', DIR2)], 'two', memory.group_identity(group))
        self.assertEqual(result['exited'], 2)
        self.assertIsNotNone(root.poll())
        self.assertIsNotNone(helper.poll())
        self.assertIsNone(independent.poll())
