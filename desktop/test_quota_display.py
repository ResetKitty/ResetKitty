"""Offline coverage for time, validity and muted quota rows."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from resetkitty import app, limits, pet, strings

T = int(datetime(2030,1,3,15,58,tzinfo=timezone.utc).timestamp())


class QuotaDisplay(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg=app.Options(Path(tmp.name))
        self.cfg.lang='zh'
        self.cfg.personal=True
        self.ui=app.Window.__new__(app.Window)
        self.ui.cfg=self.cfg
        self.ui.alerts=app.Alerts(self.cfg,'https://example.org')
        self.ui.errors={}
        self.ui.preview_until=self.ui.celebrate=0
        clock=patch.object(app.time,'time',return_value=T)
        self.now=clock.start()
        self.addCleanup(clock.stop)
        self.sample()

    def sample(self,used=100):
        data=limits.Windows(primary=dict(minutes=300,used=0,resets=T+7200),
                            secondary=dict(minutes=10080,used=used,resets=T+4500))
        data.account_id='test'
        data.allowed=used!=100
        self.ui.alerts.accept('personal',data,T)

    def test_config_defaults_and_safe_reload(self):
        self.assertFalse(self.cfg.resume5)
        self.assertEqual(self.cfg.clock,'local')
        self.cfg.resume5=True
        self.cfg.clock='UTC'
        self.cfg.save()
        saved=app.Options(self.cfg.home)
        self.assertTrue(saved.resume5)
        self.assertEqual(saved.clock,'UTC')
        self.cfg.path.write_text('{"resume5":"false","clock":["other"]}')
        saved=app.Options(self.cfg.home)
        self.assertFalse(saved.resume5)
        self.assertEqual(saved.clock,'local')

    def test_weekly_block_preserves_both_percentages(self):
        short,week=self.ui.badge_rows()
        self.assertEqual([short[1],week[1]],[100,0])
        self.assertEqual(short[2],pet.MUTED_BAR)
        self.assertNotEqual(week[2],pet.MUTED_BAR)
        self.cfg.show7=False
        self.assertEqual(self.ui.badge_rows(),[short])
        self.assertNotEqual(self.ui.status()[0],'excited')
        self.assertIn('周额度已用完',self.ui.quota_hint(app.FIVE))
        self.assertIn('17:13',self.ui.quota_hint(app.FIVE,'UTC'))
        self.sample(98)
        self.assertNotEqual(self.ui.badge_rows()[0][2],pet.MUTED_BAR)
        self.assertNotIn('周额度已用完',self.ui.quota_hint(app.FIVE))

    def test_relative_time_and_cross_date(self):
        text=self.ui.quota_hint(app.FIVE,'UTC')
        self.assertIn('15:58',text)
        self.assertIn('17:58',text)
        self.assertIn('UTC',text)
        self.assertIn('2 小时后',text)
        cn=self.ui.quota_hint(app.FIVE,'Asia/Shanghai')
        self.assertIn('23:58',cn)
        self.assertIn('01-04 01:58',cn)
        self.assertIn('UTC+08:00',cn)
        self.assertIn('2 小时后',cn)

    def test_summer_time_resolved_at_each_instant(self):
        if 'America/Los_Angeles' not in app.CLOCKS:self.skipTest('No Pacific zone database')
        moment=int(datetime(2026,3,8,9,58,tzinfo=timezone.utc).timestamp())
        self.assertIn('01:58  UTC-08:00',app.stamp_text(moment,'America/Los_Angeles'))
        self.assertIn('03:02  UTC-07:00',app.stamp_text(moment+240,'America/Los_Angeles'))

    def test_past_boundary_never_claims_availability(self):
        self.now.return_value=T+4500
        self.assertEqual([r[1] for r in self.ui.badge_rows()],[100])
        self.assertNotIn('周额度已用完',self.ui.quota_hint(app.FIVE))
        self.assertIn('待更新',self.ui.quota_hint(app.WEEK))
        self.now.return_value=T+7200
        self.assertEqual(self.ui.badge_rows(),[])
        self.assertEqual(self.ui.status()[0],'sleep')

    def test_tips_cover_all_languages(self):
        for lang in strings.LANGS:
            self.cfg.lang=lang
            self.assertTrue(self.cfg.t('resume5Title'))
            self.assertTrue(self.cfg.t('resume5Body'))
            self.assertIn('17:58',self.ui.quota_hint(app.FIVE,'UTC'))
            self.assertNotIn('{',self.ui.quota_hint(app.WEEK,'UTC'))
