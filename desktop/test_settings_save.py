"""Offline settings and login-item transactions, entirely in temporary profiles."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, Mock, patch

from resetkitty import app, startup


class SettingsSave(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        with patch.object(app.strings, 'system_language', return_value='en'):
            self.cfg = app.Options(self.home)
        w = self.w = Mock(spec=app.Window)
        w.cfg = self.cfg
        w.approved_file = w.trial = None
        w.alert_inputs = {app.FIVE: [], app.WEEK: []}
        w.visible_periods = set()
        w.epoch = {'public': 0, 'updates': 0, 'personal': 0}
        w.errors = {'public': 'old error'}
        w.companion = Mock(x=40, y=60)
        w.alerts = Mock()
        w.warn = Mock()
        w.login_at_open = False
        w.vars = {k: Mock(get=Mock(return_value=v)) for k,v in
                  dict(client='', custom=False, personal=False, login=True,
                       public=False, updates=False, resume5=True).items()}
        for name in ('enabled', 'change'):
            p = patch.object(startup, name, return_value=False)
            setattr(self, name, p.start())
            self.addCleanup(p.stop)

    def assert_pending(self, first):
        self.assertEqual(self.cfg.welcome, not first)
        self.assertTrue(self.cfg.public and self.cfg.updates)
        self.assertFalse(self.cfg.resume5)
        self.assertEqual(self.w.errors, {'public':'old error'})
        self.assertFalse(any(self.w.epoch.values()))
        self.w.start.assert_not_called()
        self.w.hide.assert_not_called()
        self.w.check.assert_not_called()
        self.w.open_panel.assert_not_called()
        self.w.alerts.reset.assert_not_called()

    def test_first_save_fails_before_enabling_login_then_retry(self):
        blocked = self.home/'options.tmp'
        blocked.mkdir()
        app.Window.apply_settings(self.w)
        self.change.assert_not_called()
        self.assert_pending(True)
        self.assertFalse(self.cfg.path.exists())
        self.w.warn.config.assert_called_with(text=self.cfg.t('saveError'))
        blocked.rmdir()
        app.Window.apply_settings(self.w)
        self.change.assert_called_once_with(True)
        self.w.start.assert_called_once_with()
        self.assertTrue(self.cfg.welcome)
        self.assertFalse(json.loads(self.cfg.path.read_text())['public'])

    def test_running_save_failure_preserves_live_settings(self):
        self.cfg.welcome = True
        self.cfg.save()
        previous = self.cfg.path.read_bytes()
        with patch.object(Path, 'replace', side_effect=PermissionError):
            app.Window.apply_settings(self.w)
        self.assert_pending(False)
        self.change.assert_not_called()
        self.assertEqual(self.cfg.path.read_bytes(), previous)
        self.assertFalse((self.home/'options.tmp').exists())

    def test_abandoned_temp_file_does_not_block_upgrade(self):
        abandoned = self.home/'options.tmp'
        abandoned.write_bytes(b'partial settings')
        app.Window.apply_settings(self.w)
        self.w.start.assert_called_once_with()
        self.assertTrue(json.loads(self.cfg.path.read_text())['welcome'])
        self.assertEqual(abandoned.read_bytes(), b'partial settings')

    def test_login_failure_restores_existing_or_absent_settings(self):
        self.change.side_effect = PermissionError
        for first in (True, False):
            with self.subTest(first=first):
                self.cfg.welcome = not first
                previous = b'{"welcome": true, "extra": 1}\n'
                if not first:
                    self.cfg.path.write_bytes(previous)
                app.Window.apply_settings(self.w)
                self.assert_pending(first)
                self.w.warn.config.assert_called_with(text=self.cfg.t('loginError'))
                if first:
                    self.assertFalse(self.cfg.path.exists())
                else:
                    self.assertEqual(self.cfg.path.read_bytes(), previous)

    def test_unchanged_switch_does_not_overwrite_external_change(self):
        self.w.login_at_open = True
        app.Window.apply_settings(self.w)
        self.change.assert_not_called()
        self.w.start.assert_called_once_with()


@unittest.skipIf(os.name == 'nt', 'POSIX paths')
class LoginFiles(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'login'
        p = patch.object(startup, 'location', return_value=self.path)
        p.start()
        self.addCleanup(p.stop)

    def test_explicit_enable_migrates_only_an_exact_old_entry(self):
        for platform, launcher in [('darwin', 'ResetKitty.app/Contents/MacOS/ResetKitty'),
                                   ('linux', 'ResetKitty-Linux-x64'), ('linux', 'ResetKitty')]:
            with (self.subTest(platform=platform, launcher=launcher),
                  patch.object(sys, 'platform', platform), patch.dict(os.environ)):
                os.environ['RESETKITTY_LAUNCHER'] = str(self.root/'old $ % & 登录'/launcher)
                old = startup.item()
                self.path.write_bytes(old)
                os.environ['RESETKITTY_LAUNCHER'] = str(self.root/'new'/launcher)
                self.assertFalse(startup.enabled())
                startup.change(False)
                self.assertEqual(self.path.read_bytes(), old)
                startup.change(True)
                self.assertEqual(self.path.read_bytes(), startup.item())
                self.assertTrue(startup.enabled())
                startup.change(False)
                self.assertFalse(self.path.exists())

    def test_unrelated_entries_and_links_are_not_replaced(self):
        with (patch.object(sys, 'platform', 'linux'),
              patch.dict(os.environ, RESETKITTY_LAUNCHER=str(self.root/'ResetKitty-Linux-x64'))):
            content = startup.item()
            for data in (content + b'Hidden=true\n', content.replace(b'ResetKitty-Linux-x64', b'Other'),
                         content.replace(b'--startup', b'--other')):
                self.path.write_bytes(data)
                with self.assertRaises((ValueError, OSError)):
                    startup.change(True)
                self.assertEqual(self.path.read_bytes(), data)
            self.path.unlink()
            foreign = self.root/'other'
            foreign.write_bytes(content)
            for link in (os.symlink, os.link):
                link(foreign, self.path)
                with self.assertRaises((ValueError, OSError)):
                    startup.change(True)
                self.assertEqual(foreign.read_bytes(), content)
                self.assertEqual(self.path.read_bytes(), content)
                self.path.unlink()

    def test_entry_changed_during_migration(self):
        with (patch.object(sys, 'platform', 'linux'),
              patch.dict(os.environ, RESETKITTY_LAUNCHER=str(self.root/'ResetKitty'))):
            old = startup.item([str(self.root/'old/ResetKitty'), '--startup'])
            self.path.write_bytes(old)
            def changed(data):
                self.path.write_bytes(b'unrelated')
                return True
            with (patch.object(startup, '_old_item', side_effect=changed),
                  self.assertRaises(ValueError)):
                startup.change(True)
            self.assertEqual(self.path.read_bytes(), b'unrelated')
            self.assertEqual(list(self.root.iterdir()), [self.path])


class LoginRegistry(unittest.TestCase):
    def test_only_canonical_windows_login_item_can_be_migrated(self):
        registry = MagicMock(REG_SZ=1, KEY_QUERY_VALUE=1, KEY_SET_VALUE=2)
        previous = subprocess.list2cmdline([r'C:\Old copy\ResetKitty-Windows-x64.exe','--startup'])
        current = [r'C:\New copy\ResetKitty-Windows-x64.exe','--startup']
        with (patch.object(startup,'os') as system, patch.dict(sys.modules, winreg=registry),
              patch.object(startup, 'command', return_value=current)):
            system.name = 'nt'
            for value in ((previous+' --extra',1), (previous,2), (r'C:\Other.exe --startup',1)):
                registry.QueryValueEx.return_value = value
                with self.assertRaises((ValueError, OSError)):
                    startup.change(True)
                registry.SetValueEx.assert_not_called()
            registry.QueryValueEx.return_value = (previous,1)
            self.assertFalse(startup.enabled())
            startup.change(False)
            registry.DeleteValue.assert_not_called()
            startup.change(True)
            registry.SetValueEx.assert_called_once()
            self.assertEqual(registry.SetValueEx.call_args.args[-1], subprocess.list2cmdline(current))
