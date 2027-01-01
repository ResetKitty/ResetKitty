import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from resetkitty import app
from test_kitty_monitor import NOW,event,row


class AppTest(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.settings=app.Options(self.home)
        self.alerts=app.Alerts(self.settings,'https://example.org')
    def test_personal_is_opt_in(self):
        self.assertFalse(self.settings.personal)
        self.assertTrue(self.settings.public)
        self.assertEqual(self.alerts.accept('personal',{'primary':row(100)},NOW),[])
        self.settings.personal=True
        self.assertEqual(self.alerts.accept('personal',{'primary':row(10)},NOW),[])
        self.assertEqual(self.alerts.accept('personal',{'primary':row(30)},NOW),[])
        updates=self.alerts.accept('personal',{'primary':row(0,NOW+500)},NOW+10)
        self.assertEqual(updates,[])
        self.assertEqual(self.alerts.windows['primary']['used'],0)
        self.assertFalse(self.alerts.refilled)
        self.assertEqual(self.alerts.accept('personal',{'primary':row(0,NOW+500)},NOW+20),[])
        self.settings.save()
        self.assertTrue(app.Options(self.home).personal)
        self.assertNotIn('primary',(self.home/'options.json').read_text())
    def test_confirmed_only_and_reenable(self):
        self.alerts.accept('public',{'checked':NOW,'events':[]},NOW)
        data={'checked':NOW,'events':[event]}
        self.assertEqual(len(self.alerts.accept('public',data,NOW)),1)
        self.assertEqual(self.alerts.accept('public',data,NOW),[])
        self.alerts.reset('public')
        self.assertEqual(self.alerts.accept('public',data,NOW),[])
    def test_reset_personal_baseline(self):
        self.settings.personal=True
        self.alerts.accept('personal',{'primary':row(87)},NOW)
        self.alerts.reset('personal')
        self.assertEqual(self.alerts.accept('personal',{'primary':row(0)},NOW+60),[])
    def test_single_active_instance(self):
        with app.instance(self.home) as first:
            self.assertTrue(first)
            with app.instance(self.home) as second:
                self.assertFalse(second)
        with app.instance(self.home) as again:
            self.assertTrue(again)

if __name__=='__main__':unittest.main()
