"""Exercise threshold edits on an isolated display, without a CLI or network.

    xvfb-run -a python -B test_threshold_ui.py
"""
from contextlib import ExitStack
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from resetkitty import app

FIVE, WEEK = app.FIVE, app.WEEK


@unittest.skipUnless(os.environ.get("DISPLAY"), "Requires an isolated X display")
class ThresholdEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        home = Path(stack.enter_context(TemporaryDirectory()))
        stack.enter_context(patch.object(app.Window, 'start'))
        stack.enter_context(patch.object(app.Window, 'check'))
        stack.enter_context(patch.object(app.limits, 'detect', return_value=('/example/codex', [])))
        stack.enter_context(patch.object(app.startup, 'enabled', return_value=False))
        stack.enter_context(patch.object(app.startup, 'change', side_effect=AssertionError('login item')))
        root = cls.root = tk.Tk()
        root.withdraw()
        cls.errors = []
        root.report_callback_exception = lambda kind, err, tb: cls.errors.append(err)
        cfg = app.Options(home)
        cfg.welcome = cfg.personal = True
        cfg.motion = cfg.public = cfg.updates = False
        cls.w = app.Window(root, cfg, app.monitor.DEFAULT)
        stack.callback(cls.w.quit)
        now = int(time.time())
        cls.w.alerts.windows = {
            'primary': dict(minutes=FIVE, used=34, resets=now+3600),
            'secondary': dict(minutes=WEEK, used=47, resets=now+86400),
        }
        cls.w.alerts.sample_at = now

    def pump(self, seconds=.04):
        until = time.monotonic()+seconds
        while time.monotonic()<until:
            self.root.update()
            time.sleep(.003)
        self.assertFalse(self.errors, self.errors)

    def setUp(self):
        self.w.cfg.levels = (65,70)
        self.w.cfg.weekly = (70,90)
        self.w.open_panel()
        # Map the new panel before forcing focus after earlier Tk roots closed.
        self.pump()
        self.root.focus_force()
        self.pump()
        self.assertEqual(self.w.visible_periods, {FIVE,WEEK})

    def values(self, period=FIVE):
        return [entry.get() for entry in self.w.alert_inputs[period]]

    def add(self, text, period=FIVE):
        self.w.add_buttons[period].invoke()
        self.pump()
        entry = self.w.alert_inputs[period][-1]
        entry.focus_force()
        self.pump()
        self.assertEqual(entry.get(), '')
        entry.insert('end', text)
        self.pump()
        return entry

    def click(self, widget):
        for kind in ('<ButtonPress-1>', '<ButtonRelease-1>'):
            widget.event_generate(kind, x=3, y=3)
            self.pump()

    def test_blank_click_merges_only_current_period(self):
        self.add('70')
        self.assertEqual(self.values(), ['65','70','70'])
        self.click(self.w.frame)
        self.assertEqual(self.values(), ['65','70'])
        self.assertEqual(self.values(WEEK), ['70','90'])

    def test_enter_merges_and_sorts(self):
        entry = self.add('65')
        self.assertEqual(self.values(), ['65','70','65'])
        entry.event_generate('<Return>')
        self.pump()
        self.assertEqual(self.values(), ['65','70'])

    def test_click_other_field_keeps_new_focus(self):
        self.add('70')
        target = self.w.alert_inputs[FIVE][0]
        self.click(target)
        self.assertIs(self.root.focus_get(), target)
        self.assertEqual(self.values(), ['65','70'])
        target.delete(1, 'end')
        target.insert('end', '4')
        self.assertEqual(target.get(), '64')

    def test_click_matching_value_keeps_the_clicked_entry(self):
        source,target = self.w.alert_inputs[FIVE]
        source.focus_force()
        self.pump()
        source.delete(0, 'end')
        source.insert(0, '70')
        self.click(target)
        self.assertEqual(self.values(), ['70'])
        self.assertIs(self.root.focus_get(), target)
        self.assertEqual(self.values(WEEK), ['70','90'])

    def test_click_next_period_keeps_its_focus(self):
        self.add('70')
        target = self.w.alert_inputs[WEEK][0]
        self.click(target)
        self.assertIs(self.root.focus_get(), target)
        self.assertEqual(self.values(), ['65','70'])
        self.assertEqual(self.values(WEEK), ['70','90'])

    def test_save_without_leaving_field(self):
        self.w.cfg.levels = (65,70,80)
        self.w.cfg.weekly = (70,90,95)
        self.w.open_panel()
        self.pump()
        for period in (FIVE,WEEK):
            entry = self.w.alert_inputs[period][-1]
            entry.delete(0,'end')
            entry.insert(0,'70')
        entry.focus_force()
        self.pump()
        self.assertEqual(self.values(WEEK), ['70','90','70'])
        self.w.apply.invoke()
        self.pump()
        self.assertEqual(self.w.warn.cget('text'), '')
        saved = app.Options(self.w.cfg.home)
        self.assertEqual(saved.levels, (65,70))
        self.assertEqual(saved.weekly, (70,90))
        self.assertEqual(self.values(), ['65','70'])
        self.assertEqual(self.values(WEEK), ['70','90'])

    def test_merge_removes_extra_scrollbar(self):
        self.w.cfg.levels = (65,70,80)
        self.w.open_panel()
        self.pump()
        self.add('70')
        self.assertTrue(self.w.scrolls[FIVE].winfo_viewable())
        self.click(self.w.frame)
        self.assertEqual(self.values(), ['65','70','80'])
        self.assertFalse(self.w.scrolls[FIVE].winfo_viewable())
        self.assertEqual(self.w.canvases[FIVE].xview(), (0.,1.))

    def test_pause_while_typing_never_reorders(self):
        entry = self.add('6')
        self.pump(.7)
        self.assertEqual(self.values(), ['65','70','6'])
        self.assertIs(self.root.focus_get(), entry)
        entry.insert('end', '1')
        self.pump(.7)
        self.assertIs(self.w.alert_inputs[FIVE][-1], entry)
        self.assertEqual(self.values(), ['65','70','61'])
        self.click(self.w.frame)
        self.assertEqual(self.values(), ['61','65','70'])


if __name__=='__main__':
    unittest.main()
