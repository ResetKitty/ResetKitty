"""Exercise failure reporting without invoking a desktop, login item or trash API."""
from contextlib import ExitStack
import ctypes
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from resetkitty import app, recycle, startup, strings


class RecycleFailureTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "settings"
        self.target = Path(tmp.name) / "Kitty"
        self.target.write_bytes(b"test")
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(recycle, "portable", return_value=self.target))
        stack.enter_context(patch.object(os, "chdir"))
        self.handlers = {platform: stack.enter_context(patch.object(recycle, handler))
                         for platform, handler in (("win32", "_windows"), ("darwin", "_mac"),
                                                   ("linux", "_linux"))}

    def test_native_error_or_timeout_returns_failure_to_ui(self):
        for platform, error in (("win32", OSError("Cancelled")),
                                ("darwin", ctypes.ArgumentError("Bad native argument")),
                                ("linux", subprocess.TimeoutExpired("gio", 30))):
            with self.subTest(platform=platform), patch.object(sys, "platform", platform):
                self.handlers[platform].side_effect = error
                self.assertFalse(recycle.finish(self.home, self.target))
                self.handlers[platform].assert_called_once_with(self.target)
                self.assertEqual(self.target.read_bytes(), b"test")

    def test_unverified_move_is_not_success(self):
        with patch.object(sys, "platform", "linux"):
            self.assertFalse(recycle.finish(self.home, self.target))
            # A path that can no longer be inspected may still be present.
            def inaccessible_target(path):
                if path == self.target:
                    raise PermissionError()
                raise FileNotFoundError()
            with patch.object(os, "lstat", side_effect=inaccessible_target):
                self.assertFalse(recycle.finish(self.home, self.target))
            self.assertEqual(self.handlers["linux"].call_count, 2)

    def test_dangling_settings_link_blocks_move(self):
        # The link exists according to lstat, even though its target does not.
        with (patch.object(sys, "platform", "linux"),
              patch.object(os, "lstat", return_value=object())):
            self.assertFalse(recycle.finish(self.home, self.target))
            self.handlers["linux"].assert_not_called()

    def run_confirmed_cleanup(self):
        with (patch.object(sys, "argv", ["Kitty", "--startup"]),
              patch.object(os, "umask"), patch.object(app, "HERE", self.target.parent),
              patch.object(app, "state_folder", return_value=self.home),
              patch.object(app, "launch", return_value=(True, self.target, "zh")),
              patch.object(app, "messagebox") as dialogs,
              patch.object(recycle, "finish", return_value=False) as finish):
            app.main()
            dialogs.showwarning.assert_called_once()
            dialogs.showerror.assert_not_called()
            return dialogs.showwarning.call_args.args[1], finish

    def test_startup_lock_permission_error_warns_before_recycling(self):
        with patch.object(Path, "unlink", autospec=True, side_effect=PermissionError) as unlink:
            message, finish = self.run_confirmed_cleanup()
        unlink.assert_called_once_with(self.home / "instance.lock", missing_ok=True)
        finish.assert_not_called()
        self.assertIn(strings.STRINGS["cleanError"]["zh"], message)
        self.assertIn(str(self.home), message)

    def test_failed_recycle_warns_with_confirmed_app_path(self):
        message, finish = self.run_confirmed_cleanup()
        self.assertFalse(self.home.exists())
        finish.assert_called_once_with(self.home, self.target)
        self.assertIn(strings.STRINGS["trashFailed"]["zh"], message)
        self.assertIn(str(self.target), message)

    def test_disabled_login_item_requires_successful_inspection(self):
        registry = Mock()
        registry.OpenKey.side_effect = PermissionError
        with (patch.object(startup, "os") as system, patch.dict(sys.modules, winreg=registry),
              patch.object(startup, "location") as location):
            location.return_value.lstat.side_effect = PermissionError
            for name in ("nt", "posix"):
                with self.subTest(name=name):
                    system.name = name
                    self.assertFalse(startup.enabled())
                    with self.assertRaises(PermissionError):
                        startup.change(False)
            registry.CreateKeyEx.assert_not_called()
            location.return_value.unlink.assert_not_called()
