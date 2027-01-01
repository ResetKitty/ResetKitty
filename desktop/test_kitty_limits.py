import json
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest import mock

from resetkitty import limits


WINDOW = {"usedPercent": 17, "windowDurationMins": 300, "resetsAt": 1900000000}
EXPECTED = {"used": 17, "minutes": 300, "resets": 1900000000}
HANDSHAKE = """
import json, sys
init = json.loads(input())
assert init["method"] == "initialize" and init["params"]["clientInfo"]["name"]
assert init["params"]["clientInfo"]["version"] == "1.8.7"
print(json.dumps({"id": init["id"], "result": {}}), flush=True)
assert json.loads(input()) == {"method": "initialized", "params": {}}
request = json.loads(input())
assert request == {"id": 2, "method": "account/rateLimits/read"}
print(json.dumps({"method": "account/rateLimits/updated", "params": {}}), flush=True)
"""


class LimitsTest(unittest.TestCase):
    def read(self, script, executable=None):
        # Exercise actual stdio and shutdown using only a synthetic server.
        spawn = subprocess.Popen
        started = []

        def fake_cli(command, **options):
            self.assertEqual(command, [executable or "fake-codex", "app-server", "--listen", "stdio://"])
            self.assertFalse(options.get("shell"))
            self.assertEqual(options["stderr"], subprocess.DEVNULL)
            proc = spawn([sys.executable, "-I", "-S", "-B", "-c", script], **options)
            started.append(proc)
            return proc

        with mock.patch.object(limits, "_path_cli", return_value="fake-codex"), \
                mock.patch.object(limits.subprocess, "Popen", side_effect=fake_cli):
            try:
                return limits.read_limits(executable)
            finally:
                self.assertEqual(len(started), 1)
                self.assertIsNotNone(started[0].poll())
                self.assertTrue(started[0].stdin.closed)
                self.assertTrue(started[0].stdout.closed)

    def test_protocol_and_current_account_only(self):
        for used in (0, 100):
            response = {"id": 2, "result": {
                "rateLimits": {"limitId": "review", "primary": WINDOW},
                "rateLimitsByLimitId": {
                    "codex": {"primary": WINDOW, "secondary": dict(WINDOW, usedPercent=used),
                              "planType": "private", "credits": {}},
                    "review": {"primary": WINDOW}
                }}}
            script = HANDSHAKE + f"print({json.dumps(response)!r}, flush=True)\nassert not sys.stdin.read()"
            self.assertEqual(self.read(script), {
                "primary": EXPECTED, "secondary": dict(EXPECTED, used=used)})

    def test_single_legacy_window(self):
        result = {"rateLimits": {"secondary": WINDOW, "primary": None}}
        self.assertEqual(limits._windows(result), {"secondary": EXPECTED})

    def test_no_review_or_other_buckets(self):
        review = {"limitId": "review", "primary": WINDOW}
        for result in ({"rateLimits": review},
                       {"rateLimits": {"limitName": "Code review", "primary": WINDOW}},
                       {"rateLimitsByLimitId": {"codex": review}},
                       {"rateLimitsByLimitId": {"review": review},
                        "rateLimits": {"primary": WINDOW}}):
            self.assertEqual(limits._windows(result), {})

    def test_partial_windows(self):
        for field, value in (("usedPercent", True), ("usedPercent", -1), ("usedPercent", 101),
                             ("windowDurationMins", None), ("windowDurationMins", 0),
                             ("resetsAt", "tomorrow"), ("resetsAt", 1900000000000)):
            bucket = {"primary": WINDOW, "secondary": {**WINDOW, field: value}}
            self.assertEqual(limits._windows({"rateLimits": bucket}), {"primary": EXPECTED})

    def test_missing_cli(self):
        with mock.patch.object(limits, "_path_cli", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "^missing$"):
                limits.read_limits()

    def test_rpc_failure_or_empty_response(self):
        for payload in ("private", '{"id":2,"error":{"message":"private"}}',
                        '{"id":2,"result":{"rateLimits":{"primary":null}}}'):
            with self.assertRaisesRegex(RuntimeError, "^unavailable$"):
                self.read(HANDSHAKE + f"print({payload!r}, flush=True)")

    def test_timeout_reaps_hung_process(self):
        with mock.patch.object(limits, "_TIMEOUT", 0.1):
            with self.assertRaisesRegex(RuntimeError, "^unavailable$"):
                self.read("import time; time.sleep(30)")



class CandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.system = "linux"
        self.machine = "x86_64"
        self.extension = self.home / ".vscode/extensions/openai.chatgpt-26.1.2-linux-x64"
        self.cli = self.extension / "bin/linux-x86_64/codex"
        for patch in (mock.patch.object(limits, "_platform", side_effect=lambda: (self.home, self.system, self.machine)),
                      mock.patch.object(limits, "_APPLICATIONS", self.home / "SystemApplications"),
                      mock.patch.object(limits, "_SYSTEM_CLI_DIRS", ()),
                      mock.patch.dict(os.environ, {"PATH": ""})):
            patch.start()
            self.addCleanup(patch.stop)

    def binary(self, file, signature=b"\x7fELF"):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(signature + b"_synthetic")
        file.chmod(0o755)
        return file

    def extension_at(self, file, signature=b"\x7fELF", publisher="OpenAI"):
        self.binary(file, signature)
        manifest = file.parents[2] / "package.json"
        manifest.write_text(json.dumps({"publisher": publisher, "name": "chatgpt"}), encoding="utf-8")

    def test_detect_never_runs_single_or_multiple_candidates(self):
        with mock.patch.object(limits.subprocess, "Popen") as spawn:
            self.assertEqual(limits.detect(), (None, []))
            self.extension_at(self.cli)
            self.assertEqual(limits.detect(), (None, [("VS Code", str(self.cli))]))
            server = self.home / ".vscode-server/extensions/openai.chatgpt-26.4.7-linux-x64/bin/linux-x86_64/codex"
            self.extension_at(server)
            self.assertCountEqual(limits.detect()[1], [("VS Code", str(self.cli)),
                                                      ("VS Code Server", str(server))])
            with self.assertRaisesRegex(RuntimeError, "^missing$"):
                limits.read_limits()
            spawn.assert_not_called()

    def test_detect_deduplicates_default_and_preserves_first_label(self):
        self.extension_at(self.cli)
        alternate = self.binary(self.home / ".local/bin/codex")
        choices = [("Default", str(self.cli)), ("Alternate", str(alternate)), ("Duplicate", str(alternate))]
        with mock.patch.object(limits, "_path_cli", return_value=str(self.cli)), \
                mock.patch.object(limits, "candidates", return_value=choices):
            self.assertEqual(limits.detect(), (str(self.cli), [("Alternate", str(alternate))]))

    @unittest.skipUnless(os.name == "posix", "Unix CLI alias")
    def test_detect_resolves_path_symlink_without_executing_it(self):
        self.extension_at(self.cli)
        alias = self.home / "alias/codex"
        alias.parent.mkdir()
        alias.symlink_to(self.cli)
        os.environ["PATH"] = str(alias.parent)
        with mock.patch.object(limits.subprocess, "Popen") as spawn:
            self.assertEqual(limits.detect(), (str(alias), []))
            spawn.assert_not_called()

    def test_detect_server_insiders_and_universal_extensions(self):
        self.machine = "aarch64"
        server = self.home / ".vscode-server-insiders/extensions/openai.chatgpt-26.10.4-linux-arm64/bin/linux-aarch64/codex"
        self.extension_at(server)
        self.assertEqual(limits.detect(), (None, [("VS Code Server Insiders", str(server))]))
        self.machine = "x86_64"
        self.system = "darwin"
        universal = self.home / ".vscode/extensions/openai.chatgpt-26.4.1/bin/macos-x86_64/codex"
        self.extension_at(universal, b"\xcf\xfa\xed\xfe")
        self.assertEqual(limits.detect(), (None, [("VS Code", str(universal))]))

    def test_discovery_never_launches_or_overrides_default(self):
        self.extension_at(self.cli)
        with mock.patch.object(limits.subprocess, "Popen") as spawn:
            self.assertEqual([path for _, path in limits.candidates()], [str(self.cli)])
            with self.assertRaisesRegex(RuntimeError, "^missing$"):
                limits.read_limits()
            spawn.assert_not_called()
        with mock.patch.object(limits, "candidates", side_effect=AssertionError("No discovery on automatic reads")):
            result = json.dumps({"id": 2, "result": {"rateLimits": {"primary": WINDOW}}})
            data = LimitsTest().read(HANDSHAKE + f"print({result!r}, flush=True)")
        self.assertEqual(data, {"primary": EXPECTED})

    def test_explicit_choice_revalidated_and_isolated(self):
        self.extension_at(self.cli)
        choice = limits.candidates()[0][1]
        response = json.dumps({"id": 2, "result": {"rateLimits": {"primary": WINDOW}}})
        data = LimitsTest().read(HANDSHAKE + f"print({response!r}, flush=True)", choice)
        self.assertEqual(data, {"primary": EXPECTED})
        self.cli.unlink()
        with mock.patch.object(limits.subprocess, "Popen") as spawn, \
                mock.patch.object(limits, "_path_cli", side_effect=AssertionError("No fallback")):
            for invalid in (choice, "", "codex", str(self.home/"codex"), choice + " --flag", False):
                with self.assertRaisesRegex(RuntimeError, "^missing$"):
                    limits.read_limits(invalid)
            spawn.assert_not_called()

    def test_alternate_clients_all_platforms(self):
        self.system, self.machine = "darwin", "arm64"
        mac = b"\xcf\xfa\xed\xfe"
        ext = self.home/".vscode-insiders/extensions/openai.chatgpt-26.8.5-darwin-arm64/bin/macos-aarch64/codex"
        desktop = self.home/"Applications/Codex.app/Contents/Resources/codex"
        current = self.home/"SystemApplications/ChatGPT.app/Contents/Resources/codex"
        self.binary(desktop, mac)
        self.binary(current, mac)
        self.extension_at(ext, mac)
        self.assertCountEqual([p for _, p in limits.candidates()], [str(desktop), str(ext), str(current)])
        self.system, self.machine = "win32", "AMD64"
        win = b"MZ\0\0"
        ext = self.home/".vscode/extensions/openai.chatgpt-26.6.1-win32-x64/bin/windows-x86_64/codex.exe"
        desktop = self.home/"AppData/Local/OpenAI/Codex/bin/a21028aa8e31/codex.exe"
        self.binary(desktop, win)
        self.extension_at(ext, win)
        self.assertCountEqual([p for _, p in limits.candidates()], [str(desktop), str(ext)])

    def test_windows_npm_cli_requires_selection(self):
        self.system, self.machine = "win32", "AMD64"
        npm = self.home / "AppData/Roaming/npm/node_modules/@openai/codex/node_modules/@openai"
        exe = npm / "codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
        self.binary(exe, b"MZ")
        self.binary(self.home / "AppData/Roaming/npm/codex.cmd", b"@echo")
        with mock.patch.object(limits.subprocess, "Popen") as spawn:
            self.assertEqual(limits.candidates(), [("Codex CLI (npm)", str(exe))])
            with self.assertRaisesRegex(RuntimeError, "^missing$"):
                limits.read_limits()
            spawn.assert_not_called()

    def test_manifest_does_not_authorize_another_program(self):
        self.extension_at(self.cli)
        manifest = self.extension / "package.json"
        for data in ('{"publisher":"openai","name":"other"}', "invalid", "null"):
            manifest.write_text(data, encoding="utf-8")
            self.assertEqual(limits.candidates(), [])

    def test_other_publishers_scripts_and_bad_paths_excluded(self):
        self.extension_at(self.cli, publisher="unknown")
        self.extension_at(self.home/".vscode/extensions/openai.chatgpt-evil/bin/linux-x86_64/codex")
        self.extension_at(self.home/".vscode/extensions/openai.chatgpt-1.2.3-darwin-x64/bin/linux-x86_64/codex")
        self.binary(self.home/".local/bin/codex", b"#!/bin/sh")
        self.assertEqual(limits.candidates(), [])
        self.extension_at(self.cli, b"#!/bin/sh")
        self.assertEqual(limits.candidates(), [])

    @unittest.skipUnless(os.name == "posix", "Unix permissions and links")
    def test_untrusted_links_and_permissions_excluded(self):
        self.extension_at(self.cli)
        self.cli.chmod(0o777)
        self.assertEqual(limits.candidates(), [])
        self.cli.chmod(0o755)
        self.cli.parent.chmod(0o777)
        self.assertEqual(limits.candidates(), [])
        self.cli.parent.chmod(0o755)
        self.cli.unlink()
        self.cli.symlink_to(self.binary(self.home / "elsewhere/codex"))
        self.assertEqual(limits.candidates(), [])

    def test_automatic_path_ignores_empty_and_relative_entries(self):
        os.environ["PATH"] = os.pathsep.join(["", ".", "relative"])
        self.assertIsNone(limits._path_cli())
        name = "codex.exe" if os.name == "nt" else "codex"
        cli = self.binary(self.home / "installed cli" / name, b"MZ\0\0" if os.name == "nt" else b"\x7fELF")
        os.environ["PATH"] += os.pathsep + str(cli.parent)
        self.assertEqual(limits._path_cli(), str(cli))


if __name__ == "__main__":
    unittest.main()
