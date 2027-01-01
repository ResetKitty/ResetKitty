"""Manual Codex selection, using synthetic local files and in-memory stdio only."""
from io import BytesIO
import json
import os
from pathlib import Path, PureWindowsPath
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from resetkitty import limits


NAME = "codex.exe" if os.name == "nt" else "codex"
MAGIC = {"win32": b"MZ\x00\x00", "darwin": b"\xcf\xfa\xed\xfe"}.get(sys.platform, b"\x7fELF")


class ManualLimits(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.cli = self.binary(self.home / "手动 CLI" / NAME)
        self.spawn = self.replace(limits.subprocess, "Popen", side_effect=AssertionError("Unexpected launch"))
        self.path_lookup = limits._path_cli
        self.default = self.replace(limits, "_path_cli", return_value=str(self.home / "default" / NAME))
        self.choices = self.replace(limits, "candidates", return_value=[])
        self.replace(limits.Path, "home", return_value=self.home)

    def replace(self, obj, key, **kwargs):
        replacement = patch.object(obj, key, **kwargs)
        self.addCleanup(replacement.stop)
        return replacement.start()

    @staticmethod
    def binary(path, data=MAGIC + b"synthetic"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o755)
        return path

    def approve(self):
        identity = limits.manual_file(self.cli)
        self.assertIsInstance(identity, tuple)
        self.assertEqual(identity[0], str(self.cli))
        return identity

    def rejected(self, path, approval):
        with self.assertRaisesRegex(RuntimeError, "^missing$"):
            limits.read_limits(path, approval=approval)
        self.spawn.assert_not_called()
        self.default.assert_not_called()
        self.choices.assert_not_called()

    def test_normalized_path_and_quotes_without_launching(self):
        expected = self.approve()
        for choice in (str(self.cli), f'  "{self.cli}"  ', f"  {self.cli}  "):
            with self.subTest(choice=choice):
                self.assertEqual(limits.manual_file(choice), expected)
        self.spawn.assert_not_called()
        self.default.assert_not_called()
        self.choices.assert_not_called()

    def test_invalid_input_rejected_before_file_access(self):
        bad = [None, 0, False, {}, [], b"codex", "", " ", '""', NAME, "./" + NAME,
               str(self.cli) + " --help", str(self.cli) + ";other", str(self.cli) + ".cmd",
               str(self.cli) + ".bat", str(self.cli) + ".ps1", str(self.cli) + ".py",
               str(self.cli.parent / ".." / NAME), "//server/share/" + NAME,
               "\\\\server\\share\\" + NAME, "https://invalid.example/" + NAME,
               str(self.home / ("a" * 4097) / NAME)]
        bad.extend(str(self.home / ("test" + char) / NAME)
                   for char in ("\n", "\r", "\t", "\0", "\x7f", "\u202e", "\u2067", "\u2069"))
        with patch.object(limits, "_native", side_effect=AssertionError("Unexpected file probe")):
            for value in bad:
                with self.subTest(value=str(value)[:100]):
                    self.assertIsNone(limits.manual_file(value))
        self.spawn.assert_not_called()

    def test_windows_unc_device_drive_relative_and_ads_are_not_probed(self):
        # Test Windows path syntax without looking at any drive or network share.
        with patch.object(limits, "Path", PureWindowsPath), patch.object(limits, "os", Mock(name="nt")) as win, \
                patch.object(limits, "_native", side_effect=AssertionError("Unexpected file probe")):
            win.name = "nt"
            for path in (r"\\server\share\codex.exe", r"\\?\C:\bin\codex.exe", r"\\.\C:\codex.exe",
                         r"C:bin\codex.exe", r"C:\file:stream\codex.exe", r"C:\bin\codex.exe:foo",
                         r"C:\bin\..\codex.exe", r"C:\bin\codex.cmd"):
                with self.subTest(path=path):
                    self.assertIsNone(limits.manual_file(path))

    def test_directories_missing_files_scripts_and_other_programs(self):
        folder = self.home / "directory" / NAME
        folder.mkdir(parents=True)
        script = self.binary(self.home / "script" / NAME, b"#!/bin/sh\nexit 0\n")
        other = self.binary(self.home / "other.exe")
        for path in (folder, self.home / "missing" / NAME, script, other):
            with self.subTest(path=path):
                self.assertIsNone(limits.manual_file(path))
        self.spawn.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "Unix mode bits and links")
    def test_untrusted_links_permissions_and_special_files(self):
        approval = self.approve()
        for mode in (0o600, 0o777):
            self.cli.chmod(mode)
            self.assertIsNone(limits.manual_file(self.cli))
        self.cli.chmod(0o755)
        self.cli.parent.chmod(0o777)
        self.assertIsNone(limits.manual_file(self.cli))
        self.cli.parent.chmod(0o755)
        alias = self.home / "alias"
        alias.symlink_to(self.cli.parent, target_is_directory=True)
        self.assertIsNone(limits.manual_file(alias / NAME))
        other = self.home / "other"
        self.cli.rename(other)
        self.cli.symlink_to(other)
        self.assertIsNone(limits.manual_file(self.cli))
        self.rejected(self.cli, approval)
        self.cli.unlink()
        os.link(other, self.cli)
        self.assertIsNone(limits.manual_file(self.cli))
        self.cli.unlink()
        os.mkfifo(self.cli)
        self.assertIsNone(limits.manual_file(self.cli))

    def test_manual_validation_does_not_bypass_candidate_allowlist(self):
        self.approve()
        for value in (self.cli, str(self.cli)):
            with self.assertRaisesRegex(RuntimeError, "^missing$"):
                limits.read_limits(value)
        self.choices.assert_called()
        self.default.assert_not_called()
        self.spawn.assert_not_called()

    def test_manual_approval_bound_to_selected_path_and_file(self):
        approved = self.approve()
        other = self.binary(self.home / "another" / NAME)
        for value in (None, "", other, str(other)):
            self.rejected(value, approved)
        self.rejected(self.cli, list(approved))  # serialized JSON is not a session approval
        self.cli.rename(self.home / "previous")
        self.rejected(self.cli, approved)
        self.binary(self.cli)
        self.assertNotEqual(self.approve(), approved)
        self.rejected(self.cli, approved)

    def test_changed_in_place_never_falls_back_to_another_source(self):
        approved = self.approve()
        self.choices.return_value = [("VS Code", str(self.cli))]
        self.cli.write_bytes(MAGIC + b"updated application")
        self.assertNotEqual(self.approve(), approved)
        self.rejected(self.cli, approved)

    def fake_server(self):
        reply = {"id": 2, "result": {"rateLimits": {"primary": {
            "usedPercent": 37, "windowDurationMins": 300, "resetsAt": 2_000_000_000}}}}
        proc = Mock()
        proc.stdout = BytesIO(b'{"id":1,"result":{}}\n' + json.dumps(reply).encode() + b"\n")
        self.spawn.side_effect = None
        self.spawn.return_value = proc
        return proc

    def test_approved_path_is_one_argument_and_only_reads_limits(self):
        approved = self.approve()
        proc = self.fake_server()
        result = limits.read_limits(f' "{self.cli}" ', approval=approved)
        self.assertEqual(result["primary"]["used"], 37)
        self.spawn.assert_called_once()
        args, options = self.spawn.call_args
        self.assertEqual(args, ([str(self.cli), "app-server", "--listen", "stdio://"],))
        self.assertFalse(options.get("shell", False))
        self.assertEqual(options["cwd"], self.home)
        self.assertEqual(options["stdin"], subprocess.PIPE)
        self.assertEqual(options["stdout"], subprocess.PIPE)
        self.assertEqual(options["stderr"], subprocess.DEVNULL)
        requests = [json.loads(call.args[0]) for call in proc.stdin.write.call_args_list]
        self.assertEqual([msg["method"] for msg in requests],
                         ["initialize", "initialized", "account/rateLimits/read"])
        self.assertEqual(requests[-1], {"id": 2, "method": "account/rateLimits/read"})
        proc.stdin.close.assert_called_once()
        proc.wait.assert_called_once()
        self.assertTrue(proc.stdout.closed)
        self.default.assert_not_called()
        self.choices.assert_not_called()

    def test_missing_at_launch_does_not_retry_path(self):
        approved = self.approve()
        self.spawn.side_effect = FileNotFoundError("synthetic")
        with self.assertRaisesRegex(RuntimeError, "^missing$"):
            limits.read_limits(self.cli, approval=approved)
        self.spawn.assert_called_once()
        self.default.assert_not_called()
        self.choices.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "Unix PATH wrapper")
    def test_path_wrapper_works_only_via_automatic_selection(self):
        wrapper = self.binary(self.home / "wrapper" / NAME, b"#!/bin/sh\nexit 0\n")
        self.default.side_effect = self.path_lookup
        self.assertIsNone(limits.manual_file(wrapper))
        self.fake_server()
        with patch.object(limits.os, "environ", {"PATH": str(wrapper.parent)}):
            self.assertEqual(limits.read_limits()["primary"]["used"], 37)
        self.assertEqual(self.spawn.call_args.args[0][0], str(wrapper))
        self.choices.assert_not_called()


if __name__ == "__main__":
    unittest.main()
