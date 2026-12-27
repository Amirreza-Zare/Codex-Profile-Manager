"""Synthetic notifications. No live desktop or subprocesses."""
from dataclasses import replace
import time
import unittest
from unittest.mock import Mock

from engine.popups import Board, Notice
from engine.tray import Tray


class NoticeTests(unittest.TestCase):
    def setUp(self):
        self.tray = Tray()
        self.tray._start = Mock()
        self.a = Notice('11111111-2222-4333-8444-555555555555', 'a'*64, 'Sample',
                        'waiting', 'Example', False, time.monotonic()+60)
        self.b = replace(self.a, key='native', root='b'*64)
        self.board = Board.__new__(Board)
        self.board.windows = {10:self.a, 20:self.b}
        self.board.pressed = None
        self.board.owner = 1
        self.board.scale = 1
        self.board.u = Mock()
        self.board.activate = self.tray._activate
        self.board.arrange = Mock()

    def click(self, hwnd, x=42, y=50):
        for msg in (0x201, 0x202):
            self.board.message(hwnd, msg, x | y << 16)

    def test_overlapping_notifications_are_bound_to_each_window(self):
        self.click(10)
        self.tray._start.assert_called_once_with('Codex-Profile-Manager.ps1', '-ProfileId',
                                               self.a.key, '-NoticeRoot', self.a.root)
        self.assertTrue(self.tray.opening(self.a.key))
        self.assertFalse(self.tray.opening(self.b.key))
        self.click(20)
        self.tray._start.assert_called_with('Codex-Profile-Manager.ps1', '-ProfileId',
                                          self.b.key, '-NoticeRoot', self.b.root)

    def test_label_is_never_passed_to_launcher(self):
        self.tray._activate(replace(self.a, label='native " -ProfileId native', fa=True))
        self.assertEqual(self.tray._start.call_args.args[2], self.a.key)
        self.assertEqual(len(self.tray._start.call_args.args), 5)

    def test_dismiss_and_mismatched_mouse_events_have_no_action(self):
        self.board.message(10, 0x201, 50)
        self.board.message(20, 0x202, 50)
        self.click(10, 350, 15)
        self.tray._start.assert_not_called()
        self.assertEqual(list(self.board.windows), [20])

    def test_expired_missing_and_malformed_targets_never_fall_back(self):
        for change in ({'until':0}, {'key':''}, {'key':'native -x'}, {'root':''}, {'root':'bad'}):
            self.tray._activate(replace(self.a, **change))
        self.tray.disable.set()
        self.tray._activate(self.a)
        self.tray._start.assert_not_called()

    def test_click_once_and_deduplicate_while_opening(self):
        self.click(10)
        self.tray._activate(self.a)
        self.tray._start.assert_called_once()

    def test_removed_or_replaced_groups_lose_their_notices(self):
        import queue
        self.board.queue = queue.SimpleQueue()
        self.board.queue.put({self.b.key:(self.b.root,self.b.until+5), self.a.key:('c'*64,self.a.until)})
        self.board.deliver()
        self.assertEqual(list(self.board.windows), [20])
        self.assertEqual(self.board.windows[20].until, self.b.until+5)
        self.board.queue.put({})
        self.board.deliver()
        self.assertEqual(self.board.windows, {})
        self.tray._start.assert_not_called()

    def test_non_actionable_status_only_opens_dashboard(self):
        self.tray._activate(replace(self.a, event='stopped'))
        self.tray._start.assert_called_once_with('Desktop.ps1', '-Locale', 'en')
