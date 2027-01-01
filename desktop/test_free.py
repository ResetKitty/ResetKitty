import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from resetkitty import app, limits

NOW = 1900000000

class FreeDesktop(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.opt = app.Options(self.home)
        self.opt.personal = True
        self.alerts = app.Alerts(self.opt, app.monitor.DEFAULT)

    def read(self, five=10, weekly=12, account='first', allowed=True, expires=(), now=NOW):
        data = limits.Windows(primary=dict(minutes=300, used=five, resets=NOW+9000),
                              secondary=dict(minutes=10080, used=weekly, resets=NOW+110000))
        data.allowed, data.account_id, data.expiries = allowed, account, expires
        return self.alerts.accept('personal', data, now)

    def test_size_persists_and_recovers(self):
        self.assertEqual(app.SIZES, (50,75,100,125,150,175,200))
        for size in app.SIZES:
            self.opt.scale = size
            self.opt.save()
            self.assertEqual(app.Options(self.home).scale, size)
        for size in ('150', True, 0, None, 1000, 80, 125.0):
            self.opt.path.write_text(json.dumps(dict(scale=size)))
            self.assertEqual(app.Options(self.home).scale, 100)

    def test_short_reset_silent_weekly_factual(self):
        self.read(98,98)
        self.assertFalse(self.read(0,98))
        self.assertFalse(self.alerts.refilled)
        messages = self.read(0,1,allowed=None)
        self.assertEqual(len(messages),1)
        self.assertIn('2% → 99%',messages[0][1])
        self.assertFalse(self.alerts.refilled)
        self.assertFalse(self.read(0,0,account='second'))
        self.assertFalse(self.alerts.refilled)
        self.read(0,78,account='second')
        self.assertEqual(len(self.read(0,10,account='second')),1)
        self.assertTrue(self.alerts.refilled)
        self.opt.week=False
        self.assertFalse(self.read(0,4,account='second'))

    def test_expiry_lifetime_and_opt_out(self):
        due = (NOW+86400,)*2 + (NOW+86401,)
        message = self.read(expires=due)
        self.assertEqual(len(message),1)
        self.assertIn('× 2',message[0][1])
        self.assertFalse(self.read(expires=due))
        self.assertEqual(len(self.read(expires=due,now=NOW+300)),1)
        self.assertFalse(self.read(expires=due,now=NOW+600))
        self.assertFalse(self.read(expires=(NOW-1,NOW)))
        self.opt.tickets=False
        self.assertFalse(self.read(expires=(NOW+900,)))
        self.opt.save()
        self.assertFalse(app.Options(self.home).tickets)
        self.opt.tickets=True
        self.opt.personal=False
        self.assertFalse(self.read(expires=(NOW+900,)))

    def test_history_and_metadata_not_in_preferences(self):
        for i in range(4):
            self.read(five=43+i*3,account='private-account',now=NOW+300*i,expires=(NOW+9999,))
        self.assertEqual(self.alerts.estimate,{300:80})
        self.read(five=55,account='other',now=NOW+1200)
        self.assertFalse(self.alerts.estimate)
        self.opt.save()
        for private in ('private-account','other','expires','history',str(NOW+9999)):
            self.assertNotIn(private,self.opt.path.read_text())
