"""Offline checks for relative times, tray fallback and the visibility preference."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from resetkitty import app, limits, strings

NOW=1_900_000_000

class SinglePanel(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg=app.Options(Path(tmp.name))
        self.cfg.lang='zh'
        self.cfg.personal=True
        self.cfg.welcome=True
        self.view=app.Window.__new__(app.Window)
        self.view.cfg=self.cfg
        self.view.tray=None
        self.view.tray_busy=False
        self.view.page=None
        self.view.errors={}
        self.view.companion=Mock()
        self.view.root=Mock()
        self.view.clear_tip=Mock()
        self.view.show=Mock()
        self.view.alerts=app.Alerts(self.cfg,'https://example.org')

    def test_no_dates_for_public_confirmation(self):
        self.assertFalse(self.view.alerts.accept('public',dict(checked=NOW,events=[]),NOW))
        event=dict(id='1099999999999999999',day='2030-03-17',ts=NOW+20)
        alerts=self.view.alerts.accept('public',dict(checked=NOW+30,events=[event]),NOW+31)
        self.assertEqual(len(alerts),1)
        self.assertIn('Tibo',alerts[0][1])
        self.assertNotIn(event['day'],str(alerts))
        self.assertNotIn(' PT',str(alerts))

    def test_elapsed_and_upcoming(self):
        for age,want in [(-1,'刚刚'),(0,'刚刚'),(59,'刚刚'),(60,'1 分钟前'),(480,'8 分钟前'),(3600,'1 小时前'),(172800,'2 天前')]:
            self.assertEqual(app.relative_time(self.cfg,age),want)
        for age,want in [(0,self.cfg.t('expired')),(40,self.cfg.t('soon')),(60,'1 分钟后'),(3600,'1 小时后'),(86400,'1 天后')]:
            self.assertEqual(app.relative_time(self.cfg,age,future=True),want)

    def test_countdowns_are_recomputed_in_history(self):
        snap=limits.Windows(primary={'minutes':300,'resets':NOW+4000,'used':16})
        snap.expiries=(NOW+7200,)*2
        msg=self.view.alerts.accept('personal',snap,NOW)[0][1]
        self.assertIn('× 2',msg)
        self.assertIn('2 小时后',msg)
        with patch.object(app.time,'time',return_value=NOW+7200-480):
            self.assertIn('8 分钟后',self.view.notice_text(msg))
        with patch.object(app.time,'time',return_value=NOW+7201):
            self.assertIn(self.cfg.t('expired'),self.view.notice_text(msg))
        self.assertFalse(self.view.alerts.accept('personal',snap,NOW+300))

    def test_countdowns_do_not_use_the_calendar(self):
        for lang in strings.LANGS:
            self.cfg.lang=lang
            for age in (0,40,360,12700,129600):
                for future in (True,False):
                    label=app.relative_time(self.cfg,age,future=future)
                    self.assertTrue(label)
                    self.assertNotRegex(label,r'[{}]|\d[:/-]\d')

    def test_only_existing_selected_bars(self):
        row={'minutes':300,'resets':NOW+4000,'used':80}
        week={'minutes':10080,'resets':NOW+10000,'used':2}
        self.view.alerts.accept('personal',{'primary':row},NOW)
        self.assertEqual([v[1] for v in self.view.badge_rows()],[20])
        self.cfg.show5=False
        self.assertEqual(self.view.badge_rows(),[])
        self.view.alerts.accept('personal',{'primary':row,'secondary':week},NOW+10)
        self.assertEqual([v[1] for v in self.view.badge_rows()],[98])
        self.assertTrue(self.cfg.five and self.cfg.week)
        self.cfg.save()
        saved=app.Options(self.cfg.home)
        self.assertFalse(saved.show5)
        self.assertTrue(saved.show7)
        self.assertFalse(hasattr(saved,'autoBadge'))

    def test_minimize_without_a_tray_keeps_cat_reachable(self):
        self.view.make_tray=Mock(return_value=None)
        self.view.to_tray()
        self.view.show.assert_called_once()
        self.view.root.withdraw.assert_not_called()
        self.view.companion.win.withdraw.assert_not_called()
        self.assertIsNone(self.view.tray)

    def test_failed_install_keeps_the_settings_page(self):
        self.view.make_tray=Mock(side_effect=OSError('unavailable'))
        self.view.page='settings'
        self.view.to_tray()
        self.assertFalse(self.view.tray_busy)
        self.view.root.withdraw.assert_not_called()
        self.view.companion.win.withdraw.assert_not_called()

    def test_one_icon_click_and_repeat_restore(self):
        icon=Mock()
        self.view.make_tray=Mock(return_value=icon)
        self.view.to_tray()
        self.view.to_tray()
        self.view.make_tray.assert_called_once()
        self.view.companion.win.withdraw.assert_called_once()
        self.view.restore_tray()
        self.view.restore_tray()
        self.view.companion.win.deiconify.assert_called_once()
        self.view.root.deiconify.assert_not_called()
        icon.close.assert_called_once()
        self.assertIsNone(self.view.tray)

    def test_scroll_stops_at_minimum_without_minimizing(self):
        self.view.companion.scale=75
        self.view.set_scale=Mock()
        self.view.to_tray=Mock()
        self.view.wheel_size(-1)
        self.view.set_scale.assert_called_once_with(50)
        self.view.to_tray.assert_not_called()
        self.view.companion.scale=50
        self.view.wheel_size(-1)
        self.view.to_tray.assert_not_called()
        self.view.set_scale.assert_called_once()

    def test_first_run_cannot_disappear_into_tray(self):
        self.cfg.welcome=False
        self.view.make_tray=Mock()
        self.view.to_tray()
        self.view.wheel_size(-1)
        self.view.make_tray.assert_not_called()

