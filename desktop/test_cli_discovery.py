"""Regression cases for a desktop session without the login shell PATH."""
from io import BytesIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from resetkitty import limits


class DesktopDiscovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.daemon = self.home / ".codex/packages/app-server-daemon"
        self.system = "linux"
        for item in (patch.dict(os.environ, {"PATH": ""}),
                     patch.object(limits, "_SYSTEM_CLI_DIRS", ()),
                     patch.object(limits, "_APPLICATIONS", self.home / "Applications"),
                     patch.object(limits, "_platform", side_effect=lambda: (self.home, self.system, "x86_64")),
                     patch.object(limits.subprocess, "Popen")):
            self.addCleanup(item.stop)
            self.spawn = item.start()

    @staticmethod
    def binary(path, magic=b"\x7fELF"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(magic + b"synthetic")
        path.chmod(0o755)
        return path

    @unittest.skipUnless(os.name == "posix", "POSIX release link")
    def test_xfce_detect_and_read_same_native_cli(self):
        self.binary(self.home / "bin/codex", b"#!/bin/sh\n")
        release = self.daemon / "releases/0.180.0-x86_64-unknown-linux-musl"
        native = self.binary(release / "bin/codex")
        (self.daemon / "current").symlink_to(release)
        self.assertEqual(limits.detect(), (str(native), []))
        self.spawn.assert_not_called()
        proc = self.spawn.return_value
        proc.stdin = BytesIO()
        proc.stdout = BytesIO(b'{"id":1,"result":{}}\n{"id":2,"result":{"rateLimits":'
                              b'{"primary":{"usedPercent":40,"windowDurationMins":300,"resetsAt":1900000000}}}}\n')
        self.assertEqual(limits.read_limits()["primary"]["used"], 40)
        self.assertEqual(self.spawn.call_args.args[0], [str(native), "app-server", "--listen", "stdio://"])

    @unittest.skipUnless(os.name == "posix", "POSIX release link")
    def test_no_old_versions_escapes_chained_links_or_scripts(self):
        release = self.daemon / "releases/1.0"
        self.binary(release / "bin/codex")
        self.binary(self.home / "other/bin/codex")
        alias = self.daemon / "releases/alias"
        alias.symlink_to(release)
        current = self.daemon / "current"
        self.assertEqual(limits.detect(), (None, []))
        for invalid in (self.home / "other", alias, "releases/missing"):
            current.symlink_to(invalid)
            self.assertEqual(limits.detect(), (None, []))
            current.unlink()
        current.symlink_to("releases/1.0")
        self.assertEqual(limits.detect()[0], str(release / "bin/codex"))
        self.binary(release / "bin/codex", b"#!/bin/sh\n")
        with self.assertRaisesRegex(RuntimeError, "^missing$"):
            limits.read_limits()
        self.spawn.assert_not_called()

    def test_standalone_native_locations_and_path_precedence(self):
        for system, path, header in (
            ("win32", "AppData/Local/Programs/OpenAI/Codex/bin/codex.exe", b"MZ"),
            ("darwin", ".local/bin/codex", b"\xcf\xfa\xed\xfe"),
            ("linux", "bin/codex", b"\x7fELF"),
        ):
            self.system = system
            native = self.binary(self.home / path, header)
            self.assertEqual(limits.detect(), (str(native), []))
            native.unlink()
        self.binary(self.home / ".local/bin/codex")
        override = self.binary(self.home / "preferred" / ("codex.exe" if os.name=="nt" else "codex"))
        os.environ["PATH"] = str(override.parent)
        self.assertEqual(limits.detect()[0], str(override))
        self.spawn.assert_not_called()


if __name__ == "__main__":
    unittest.main()
