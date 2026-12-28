"""Synthetic WinRT transport. No live desktop or subprocesses."""
import ctypes
from ctypes import wintypes
from dataclasses import replace
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

from engine.popups import Board, Notice
from engine.tray import Tray


class NoticeTests(unittest.TestCase):
    def setUp(self):
        timer = patch('time.monotonic', return_value=100)
        self.clock = timer.start()
        self.addCleanup(timer.stop)
        self.tray = Tray()
        self.tray._start = Mock()
        self.a = Notice('11111111-2222-4333-8444-555555555555', 'a'*64, 'Sample',
                        'waiting', 'Example', False, 160)
        self.b = replace(self.a, key='native', root='b'*64)
        self.win = Mock()
        self.win.contains.return_value = True
        self.board = Board(Mock(), 1, self.tray._activate, self.win)
        self.duration = 5
        def read_duration(action, ui_param, output, flags):
            self.assertEqual((action, ui_param, flags), (0x2016, 0, 0))
            ctypes.cast(output, ctypes.POINTER(wintypes.ULONG))[0] = self.duration
            return True
        self.board.u.SystemParametersInfoW.side_effect = read_duration
        self.tray.board = self.board

    def send(self, *messages):
        for message in messages:
            self.board.post(message)
        self.board.deliver()

    def test_overlapping_notifications_have_separate_targets(self):
        self.send(self.a, self.b)
        a, b = self.board.entries.values()
        self.assertNotEqual(a.tag, b.tag)
        self.send(a.token)
        self.tray._start.assert_called_once_with('Codex-Profile-Manager.ps1', '-ProfileId',
                                               self.a.key, '-NoticeRoot', self.a.root)
        self.assertTrue(self.tray.opening(self.a.key))
        self.assertFalse(self.tray.opening(self.b.key))
        self.send(b.token)
        self.tray._start.assert_called_with('Codex-Profile-Manager.ps1', '-ProfileId',
                                          self.b.key, '-NoticeRoot', self.b.root)

    def test_label_is_only_text_and_token_is_opaque(self):
        label = 'A & B <action/> " -ProfileId native'
        self.send(replace(self.a, label=label, fa=True))
        tag, xml, seconds = self.win.show.call_args.args
        doc = ET.fromstring(xml)
        self.assertEqual(doc.find('.//text').text, label)
        self.assertEqual(doc.find('.//text').get('lang'), 'fa-IR')
        self.assertEqual(len(doc.findall('.//action')), 1)
        button = doc.find('.//action')
        self.assertEqual(button.get('content'), 'بازگشایی')
        self.assertEqual(button.get('arguments'), doc.get('launch'))
        self.assertNotIn(self.a.key, xml)
        self.assertNotIn(self.a.root, xml)
        self.send(doc.get('launch'))
        self.assertEqual(self.tray._start.call_args.args[2], self.a.key)
        self.assertEqual(len(self.tray._start.call_args.args), 5)

    def test_removed_or_replaced_groups_lose_their_notices(self):
        self.send(self.a, self.b)
        a, b = self.board.entries.values()
        self.send({self.b.key:(self.b.root,165), self.a.key:('c'*64,160)})
        self.assertEqual(list(self.board.entries), [self.b.key])
        self.assertEqual(b.notice.until, 160)
        self.send({}, a.token, b.token)
        self.assertFalse(self.board.entries)
        self.tray._start.assert_not_called()

    def test_click_once_and_deduplicate_while_opening(self):
        self.send(self.a)
        token = self.board.entries[self.a.key].token
        self.send('native', self.a.key, token, token)
        self.tray._activate(self.a)
        self.tray._start.assert_called_once()

    def test_expired_missing_and_malformed_targets_never_fall_back(self):
        for change in ({'until':0}, {'key':''}, {'key':'native -x'}, {'root':''}, {'root':'bad'}):
            self.tray._activate(replace(self.a, **change))
        self.tray.disable.set()
        self.tray._activate(self.a)
        self.tray._start.assert_not_called()

    def test_medium_banner_then_silent_center_until_deadline(self):
        self.send(self.a)
        tag, xml, seconds = self.win.show.call_args.args
        self.assertEqual(seconds, 60)
        self.assertEqual(ET.fromstring(xml).get('duration'), 'long')
        self.board.u.SetTimer.assert_called_with(1, 1, 15000, None)
        for t in (101, 105, 110, 114.9):
            self.clock.return_value = t
            self.send({self.a.key: (self.a.root, 160)})
        self.win.show.assert_called_once()
        self.clock.return_value = 115
        self.board.tick()
        self.win.remove.assert_called_once_with(tag)
        replacement = self.win.show.call_args
        self.assertEqual(replacement.args[0], tag)
        self.assertEqual(replacement.args[2], 45)
        self.assertTrue(replacement.kwargs['silent'])
        self.assertEqual(ET.fromstring(replacement.args[1]).find('audio').get('silent'), 'true')
        for t in (120, 155, 159, 160):
            self.clock.return_value = t
            self.board.tick()
        self.assertEqual(self.win.show.call_count, 2)
        self.assertFalse(self.board.entries)
        self.tray._start.assert_not_called()

    def test_longer_windows_preferences_leave_banner_timing_to_windows(self):
        for duration in (15, 30, 300):
            with self.subTest(duration=duration):
                self.clock.return_value = 100
                self.duration = duration
                self.win.reset_mock()
                self.send(self.a)
                self.assertIsNone(ET.fromstring(self.win.show.call_args.args[1]).get('duration'))
                self.board.u.SetTimer.assert_called_with(1, 1, 60000, None)
                self.clock.return_value = 116
                self.board.tick()
                self.win.remove.assert_not_called()
                self.win.show.assert_called_once()
                self.clock.return_value = 160
                self.board.tick()
                self.assertFalse(self.board.entries)
                self.win.remove.assert_called_once()

    def test_new_notice_picks_up_accessibility_change_without_restarting(self):
        self.send(self.a)
        self.duration = 30
        self.send(self.b)
        self.assertEqual(self.board.entries[self.a.key].hide_at, 115)
        self.assertIsNone(self.board.entries[self.b.key].hide_at)

    def test_unavailable_duration_uses_medium_fallback(self):
        self.board.u.SystemParametersInfoW.side_effect = OSError('unavailable')
        self.send(self.a)
        self.board.u.SetTimer.assert_called_with(1, 1, 15000, None)
        self.assertEqual(self.win.show.call_args.args[2], 60)

    def test_click_from_center_at_59_seconds(self):
        self.send(self.a)
        self.clock.return_value = 115
        self.board.tick()
        token = self.board.entries[self.a.key].token
        self.clock.return_value = 159
        self.send(token)
        self.tray._start.assert_called_once_with('Codex-Profile-Manager.ps1', '-ProfileId',
                                               self.a.key, '-NoticeRoot', self.a.root)

    def test_dismissed_notice_does_not_return(self):
        self.send(self.a)
        self.win.contains.return_value = False
        self.clock.return_value = 115
        self.board.tick()
        self.win.show.assert_called_once()
        self.assertFalse(self.board.entries)
        self.tray._start.assert_not_called()

    def test_busy_replaced_by_waiting_revokes_old_token(self):
        self.send(replace(self.a, event='busy'))
        before = self.board.entries[self.a.key]
        self.send(self.a, before.token)
        self.win.remove.assert_called_once_with(before.tag)
        self.tray._start.assert_not_called()
        self.assertNotEqual(before.token, self.board.entries[self.a.key].token)

    def test_earlier_deadline_wins_over_banner(self):
        self.send(self.a, {self.a.key:(self.a.root, 103)})
        self.clock.return_value = 103
        self.board.tick()
        self.assertFalse(self.board.entries)
        self.win.show.assert_called_once()

    def test_bilingual_static_messages(self):
        for language, phrase in (('fa', 'یک دقیقه'), ('en', 'one minute')):
            self.tray.language = language
            for kind in ('busy', 'waiting', 'unknown', 'failed', 'return'):
                self.tray.notify('Sample', kind, self.a.key, self.a.root, 160)
                notice = self.board.queue.get_nowait()
                self.assertEqual(notice.until, 160)
                if kind == 'waiting':
                    self.assertIn(phrase, notice.text)
                    self.assertIsNone(notice.target(160))
        self.tray.notify('Sample', 'waiting', self.a.key, self.a.root, 102)
        self.assertEqual(self.board.queue.get_nowait().until, 102)

    def test_non_actionable_status_only_opens_dashboard(self):
        self.send(replace(self.a, event='failed'))
        self.assertIsNone(ET.fromstring(self.win.show.call_args.args[1]).find('.//action'))
        self.send(self.board.entries[self.a.key].token)
        self.tray._start.assert_called_once_with('Desktop.ps1', '-Locale', 'en')

    def test_unavailable_or_disabled_notifications_never_launch_anything(self):
        self.win.show.side_effect = OSError('disabled')
        self.send(self.a, self.b)
        self.assertFalse(self.board.entries)
        self.tray._start.assert_not_called()

    def test_closing_tray_revokes_all_tokens(self):
        self.send(self.a, self.b)
        self.board.close()
        self.assertEqual(self.win.remove.call_count, 2)
        self.win.close.assert_called_once()
        self.assertFalse(self.board.entries)
