"""Exercise first-use controls under Xvfb. No real CLI, preferences or remote access."""
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import threading
import time
import tkinter as tk
import unittest
from unittest.mock import patch
from resetkitty import app

FIVE,WEEK=app.FIVE,app.WEEK

def weekly():
    return {'primary':dict(minutes=WEEK,resets=int(time.time())+7200,used=17)}


@unittest.skipUnless(os.environ.get('DISPLAY'),'requires isolated X display')
class FirstUse(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.cfg=app.Options(Path(stack.enter_context(tempfile.TemporaryDirectory())))
        self.cfg.public=self.cfg.updates=False
        stack.enter_context(patch.object(app.startup,'enabled',return_value=False))
        stack.enter_context(patch.object(app.startup,'change',side_effect=AssertionError))
        self.detect=stack.enter_context(patch.object(app.limits,'detect',return_value=('/test/codex',[])))
        self.read=stack.enter_context(patch.object(app.limits,'read_limits',return_value=weekly()))
        self.gate=threading.Event()
        self.errors=[]
        self.root=tk.Tk()
        self.root.report_callback_exception=lambda *exc:self.errors.append(exc[1])
        self.root.withdraw()

    def tearDown(self):
        self.gate.set()
        if self.root.children:self.w.quit()
        self.assertEqual(self.errors,[])

    def pump(self,t=.06):
        stop=time.monotonic()+t
        while time.monotonic()<stop:
            self.root.update()
            time.sleep(.004)

    def open(self):
        self.w=app.Window(self.root,self.cfg,app.monitor.DEFAULT)
        self.pump()
        return self.w

    def test_settings_use_label_hints_without_info_icons(self):
        self.cfg.lang='zh'
        w=self.open()
        self.pump(.15)
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        for child in descendants(w.frame):
            if isinstance(child,tk.Canvas):
                self.assertFalse(any(child.type(i)=='text' and child.itemcget(i,'text')=='i'
                                     for i in child.find_all()))
        label=next(c for c in w.personal_switch.master.winfo_children()
                   if isinstance(c,tk.Label) and c.cget('text')==self.cfg.t('personal'))
        label.event_generate('<Enter>',x=5,y=6)
        self.pump(.52)
        self.assertTrue(w.tip and w.tip.winfo_viewable())
        self.assertIn('OpenAI',w.tip.winfo_children()[0].cget('text'))
        label.event_generate('<Leave>')
        self.assertIsNone(w.tip)
        self.read.assert_not_called()

    def test_automatic_cli_hides_other_installations(self):
        self.detect.return_value=('/test/codex',[('VS Code','/test/vs/codex'),('Codex app','/test/app/codex')])
        self.read.side_effect=lambda:self.gate.wait(3) and weekly()
        w=self.open()
        w.personal_switch.invoke()
        self.pump(.15)
        self.assertFalse(w.discovering)
        self.assertFalse(w.source_button.winfo_viewable())
        self.gate.set()
        self.pump(.55)
        self.assertEqual(w.visible_periods,{WEEK})
        self.assertFalse(w.source_button.winfo_viewable() or w.path_entry.winfo_viewable())
        w.apply.invoke()
        self.pump(.55)
        w.open_panel('settings')
        self.pump(.15)
        self.read.assert_called_once_with()
        self.assertFalse(w.source_button.winfo_viewable() or w.path_entry.winfo_viewable())
        self.read.side_effect=[RuntimeError('missing'),weekly()]
        w.refresh.invoke()
        self.pump(.55)
        self.assertTrue(w.source_button.winfo_viewable())
        w.refresh.invoke()
        self.pump(.55)
        self.assertFalse(w.source_button.winfo_viewable())
        self.assertEqual(w.visible_periods,{WEEK})
        self.assertFalse(w.cfg.client or w.cfg.custom)

    def test_failed_automatic_preview_offers_manual_choice_until_recovery(self):
        self.read.side_effect=[RuntimeError('unavailable'),weekly()]
        w=self.open()
        w.personal_switch.invoke()
        self.pump(.55)
        self.assertTrue(w.source_button.winfo_viewable())
        self.assertFalse(w.path_entry.winfo_viewable())
        w.refresh.invoke()
        self.pump(.55)
        self.assertEqual(w.visible_periods,{WEEK})
        self.assertFalse(w.source_button.winfo_viewable() or w.path_entry.winfo_viewable())
        self.assertEqual(self.read.call_count,2)

    def test_week_only_and_history(self):
        w=self.open()
        self.read.assert_not_called()
        self.assertTrue(w.recent.winfo_viewable())
        self.assertNotIn('scale',w.vars)
        self.assertFalse(hasattr(w,'cancel'))
        self.assertFalse(hasattr(w,'size_control'))
        w.personal_switch.invoke()
        self.assertFalse(w.window_checks[FIVE].winfo_viewable())
        self.pump(.55)
        self.assertEqual(w.visible_periods,{WEEK})
        self.assertFalse(w.resume5_switch.winfo_viewable())
        self.assertEqual(set(w.eyes),{WEEK})
        self.assertFalse(w.path_entry.winfo_viewable())
        self.assertEqual(w.badge_rows()[0][1],83)
        w.eyes[WEEK].event_generate('<Button-1>')
        self.assertFalse(w.badge_rows())
        w.recent.invoke()
        self.assertEqual(w.page,'history')
        w.hide()
        self.pump()
        self.assertEqual(set(w.eyes),{WEEK})
        w.apply.invoke()
        self.pump(.55)
        self.assertIsNone(w.page)
        self.assertTrue(w.companion.win.winfo_viewable())
        self.assertFalse(w.cfg.show7)
        self.read.assert_called_once_with()

    def test_empty_manual_path_is_dismissible(self):
        self.detect.return_value=(None,[])
        w=self.open()
        w.personal_switch.invoke()
        self.pump()
        self.assertTrue(w.path_entry.winfo_viewable() and w.skip_cli.winfo_viewable())
        with patch.object(app.filedialog,'askopenfilename',return_value=''):
            w.browse_button.invoke()
        self.assertFalse(w.visible_periods)
        w.skip_cli.invoke()
        self.pump()
        self.assertFalse(w.path_entry.winfo_viewable() or w.vars['personal'].get())
        w.apply.invoke()
        self.assertTrue(w.cfg.welcome)
        self.assertFalse(w.cfg.personal)
        self.assertIsNone(w.page)
        self.read.assert_not_called()

    def test_start_reuses_pending_auto_read(self):
        self.read.side_effect=lambda:(self.gate.wait(3),weekly())[1]
        w=self.open()
        w.personal_switch.invoke()
        w.apply.invoke()
        self.assertIsNone(w.page)
        self.gate.set()
        self.pump(.6)
        self.read.assert_called_once_with()
        self.assertEqual(w.badge_rows()[0][1],83)
        self.assertFalse(w.pending)

    def test_toggle_off_drops_late_preview(self):
        self.read.side_effect=lambda:(self.gate.wait(3),weekly())[1]
        w=self.open()
        w.personal_switch.invoke()
        w.personal_switch.invoke()
        self.gate.set()
        self.pump(.55)
        self.assertFalse(w.visible_periods or w.eyes or w.badge_rows())
        self.assertFalse(w.alerts.sample_at)
        self.assertFalse(self.cfg.personal)

    def test_cancel_while_scanning(self):
        self.detect.side_effect=lambda:(self.gate.wait(3),(None,[]))[1]
        w=self.open()
        w.personal_switch.invoke()
        self.assertTrue(w.discovering)
        self.root.tk.call(self.root.protocol('WM_DELETE_WINDOW'))
        self.assertFalse(self.root.children)
        self.read.assert_not_called()

    def test_escape_closes_first_use_without_cli(self):
        self.detect.return_value=(None,[])
        w=self.open()
        w.personal_switch.invoke()
        w.path_entry.focus_force()
        self.pump()
        w.path_entry.event_generate('<Escape>')
        self.assertFalse(self.root.children)
        self.read.assert_not_called()

    def test_system_language_unless_overridden(self):
        with patch.object(app.strings,'system_language',return_value='en'):
            cfg=app.Options(self.cfg.home)
            cfg.save()
        with patch.object(app.strings,'system_language',return_value='zh'):
            cfg=app.Options(self.cfg.home)
            self.assertEqual(cfg.lang,'zh')
            cfg.lang='ja'
            cfg.save()
            self.assertEqual(app.Options(self.cfg.home).lang,'ja')
        self.root.destroy()


if __name__=='__main__':unittest.main()
