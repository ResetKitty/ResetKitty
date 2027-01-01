import sys
import tempfile
from pathlib import Path
from unittest import TestCase, mock
from resetkitty import app, startup, monitor
from test_kitty_monitor import NOW, row

class Pet(TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.opt=app.Options(self.home)
        self.opt.personal=True
        self.alerts=app.Alerts(self.opt,'https://example.org')
    def read(self,n,w=6):
        return self.alerts.accept('personal',{'primary':row(n),'secondary':row(w,length=10080)},NOW)
    def test_limits(self):
        self.assertEqual(self.opt.levels,(80,95))
        self.assertEqual(self.read(78),[])
        self.assertIn('80%',self.read(80)[0][1])
        self.assertFalse(self.read(85))
        self.assertIn('95%',self.read(95)[0][1])
        self.assertFalse(self.read(99))
        self.assertFalse(self.read(12))
        self.assertEqual(len(self.read(98)),1)
        self.assertTrue(self.read(99,85))
    def test_usage_warning_shows_actual_use_only(self):
        for lang,five,week in (
                ('zh','5 小时额度已用 86%','每周额度已用 86%'),
                ('en','5-hour quota · 86% used','Weekly quota · 86% used')):
            for values,body in (((86,79),five),((79,86),week),((86,86),five+'\n'+week)):
                with self.subTest(lang=lang,values=values):
                    self.opt.lang=lang
                    self.alerts.reset('personal')
                    self.assertEqual(self.read(79,79),[])
                    self.assertEqual(self.read(*values),[(self.opt.t('usageAlert'),body)])
                    self.assertEqual(self.read(*values),[])

    def test_missing(self):
        self.assertTrue(self.read(98))
        self.assertFalse(self.read(98))
        self.assertFalse(self.alerts.accept('personal',{'secondary':row(6,length=10080)},NOW))
        self.assertFalse(self.read(98))
    def test_options(self):
        self.opt.levels=(33,66)
        self.opt.position=[13,30]
        self.opt.save()
        cfg=app.Options(self.home)
        self.assertEqual(cfg.levels,(33,66))
        self.assertEqual(cfg.position,[13,30])
        self.assertEqual(self.read(32),[])
        self.assertTrue(self.read(33))
        self.assertTrue(self.read(66))
        for vals in ((0,95),(25,101),(80,80),(95,5),('25',70),(True,95),None):
            self.assertFalse(monitor.valid_levels(vals))
    def test_pose(self):
        for used,name in [(0,'excited'),(60,'idle'),(80,'grumpy'),(95,'low'),(100,'empty'),(None,'sleep')]:
            self.assertEqual(monitor.pose(used,(80,95)),name)
    def test_versions(self):
        for version,want in [('1.1.2',True),('1.2.0',True),('1.0.0',False),('1.1.0',False),('1.1.0\nFAKE',False),('https://ab.c',False)]:
            self.assertEqual(monitor.newer(version,'1.1.0'),want)
    @mock.patch.dict('os.environ',{},clear=False)
    def test_xdg_only_on_choice(self):
        with mock.patch.dict('os.environ',{'XDG_CONFIG_HOME':str(self.home/'cfg'),'RESETKITTY_LAUNCHER':str(self.home/'reset kitty')}):
            if sys.platform!='linux':self.skipTest('Linux only')
            self.assertFalse(startup.enabled())
            startup.change(True)
            self.assertTrue(startup.enabled())
            startup.change(False)
            self.assertFalse(startup.enabled())
            self.assertFalse(any((self.home/'cfg').rglob('*.desktop')))

    def test_language_and_old_format(self):
        import json
        self.opt.path.write_text(json.dumps(dict(zh=True,levels=[72,88],welcome=True,personal=True)))
        cfg=app.Options(self.home)
        self.assertEqual((cfg.lang,cfg.weekly,cfg.levels),('zh',(72,88),(72,88)))
        for code in app.strings.LANGS:
            cfg.lang=code
            cfg.save()
            self.assertEqual(app.Options(self.home).lang,code)
            for key in app.strings.STRINGS:self.assertTrue(cfg.t(key))

    def test_periods_independent_and_empty(self):
        self.opt.levels=(40,65,87)
        self.opt.weekly=(35,90)
        self.opt.five=False
        self.assertEqual(self.read(88,34),[])
        self.assertEqual(len(self.read(20,35)),1)
        self.assertFalse(self.read(99,41))
        self.opt.week=False
        self.assertFalse(self.read(99,97))
        self.assertFalse(self.read(99,25))
        self.opt.five=True
        self.opt.levels=()
        self.assertFalse(self.read(0,25))
        self.assertFalse(self.read(100,25))
        self.opt.save()
        cfg=app.Options(self.home)
        self.assertTrue(cfg.five)
        self.assertFalse(cfg.week)
        self.assertEqual(cfg.levels,())
        self.assertEqual(cfg.weekly,(35,90))

    def test_visibility_persistence_migration(self):
        import json
        for old,want in [(0,(True,True)),(300,(True,False)),(10080,(False,True))]:
            self.opt.path.write_text(json.dumps({'badge':old}))
            cfg=app.Options(self.home)
            self.assertEqual((cfg.show5,cfg.show7),want)
        cfg.show5=cfg.show7=False
        cfg.save()
        cfg=app.Options(self.home)
        self.assertFalse(cfg.visible(300) or cfg.visible(10080))
        self.assertTrue(cfg.enabled(300) and cfg.enabled(10080))

    def test_hidden_quotas_still_alert(self):
        self.opt.show5=self.opt.show7=False
        self.assertEqual(self.read(52,74),[])
        self.assertTrue(self.read(81,96))
