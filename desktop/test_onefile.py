"""Test single-file removal with isolated executables and simulated system Trash."""
from contextlib import contextmanager
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from resetkitty import inventory, recycle, startup


@contextmanager
def standalone(platform="linux"):
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        downloads = root / "My 下载"
        downloads.mkdir()
        exe = downloads / ("Kitty.exe" if platform == "win32" else "Kitty")
        exe.write_bytes(b"app")
        note = downloads / "keep"
        note.write_bytes(b"notes")
        runtime = root / "_MEI123"
        home = root / "profile/ResetKitty"
        with (patch.dict(os.environ, {"RESETKITTY_LAUNCHER": str(exe)}),
              patch.object(sys, "platform", platform),
              patch.object(sys, "executable", str(exe)),
              patch.object(sys, "frozen", True, create=True),
              patch.object(sys, "_MEIPASS", str(runtime), create=True),
              patch.object(sys.modules["__main__"], "__file__", str(runtime / "single.py"), create=True),
              patch.object(inventory, "__file__", str(runtime / "resetkitty/inventory.py")),
              patch.object(Path, "samefile", autospec=True,
                           side_effect=lambda p, other: p == exe and other == "/proc/self/exe"),
              patch.object(recycle, "_SINGLE", inventory.single_file()),
              patch.object(os, "chdir")):
            yield exe, note, home


class StandaloneTests(unittest.TestCase):
    def test_only_running_file_can_be_recycled(self):
        for platform, handler in (("linux", "_linux"), ("win32", "_windows")):
            with self.subTest(platform=platform), standalone(platform) as (exe, note, home):
                self.assertEqual(startup.command(), [str(exe), "--startup"])
                os.environ["RESETKITTY_LAUNCHER"] = str(note)
                self.assertEqual(recycle.portable(home), exe)
                trash = home.parent.parent / "trash"
                with patch.object(recycle, handler, side_effect=lambda p: p.rename(trash)) as move:
                    self.assertFalse(recycle.finish(home, note))
                    self.assertFalse(recycle.finish(home, exe.parent))
                    home.mkdir(parents=True)
                    self.assertFalse(recycle.finish(home, exe))
                    home.rmdir()
                    move.assert_not_called()
                    self.assertTrue(recycle.finish(home, exe))
                    move.assert_called_once_with(exe)
                    self.assertEqual(trash.read_bytes(), b"app")
                    self.assertEqual(note.read_bytes(), b"notes")

    def test_replaced_hardlinked_or_changed_after_confirmation(self):
        for change in ("same bytes", "edit", "link", "symlink", "missing"):
            with self.subTest(change=change), standalone() as (exe, note, home):
                approved = recycle.portable(home)
                self.assertEqual(approved, exe)
                if change == "link":
                    os.link(exe, exe.parent / "other")
                elif change == "edit":
                    exe.write_bytes(b"changed")
                else:
                    exe.rename(exe.parent / "old")
                    if change == "same bytes":
                        exe.write_bytes(b"app")
                    if change == "symlink":
                        exe.symlink_to(note)
                with patch.object(recycle, "_linux") as move:
                    self.assertIsNone(recycle.portable(home))
                    self.assertFalse(recycle.finish(home, approved))
                    move.assert_not_called()
                self.assertEqual(note.read_bytes(), b"notes")

    def test_unavailable_trash_does_not_delete_program(self):
        with standalone() as (exe, note, home), patch.object(recycle, "_linux", side_effect=OSError):
            self.assertFalse(recycle.finish(home, exe))
            self.assertEqual(exe.read_bytes(), b"app")
            self.assertEqual(note.read_bytes(), b"notes")

    def test_unverified_runner(self):
        self.assertIsNone(inventory.single_file())
        with standalone() as (exe, _, home):
            with patch.object(Path, "samefile", return_value=False):
                self.assertIsNone(recycle.portable(home))
            with patch.object(sys.modules["__main__"], "__file__", str(exe.parent / "other.py")):
                self.assertIsNone(recycle.portable(home))
            with patch.object(recycle, "_SINGLE", None):
                self.assertIsNone(recycle.portable(home))

    def test_windows_asks_for_the_file_operation_interface_and_stops_if_unavailable(self):
        from unittest.mock import Mock
        from uuid import UUID
        dll = Mock()
        dll.GetDriveTypeW.return_value = 3
        dll.CoInitializeEx.return_value = 0
        dll.CoCreateInstance.return_value = -1
        with (patch.object(sys, "getwindowsversion", return_value=(10, 0), create=True),
              patch.object(recycle.c, "WinDLL", return_value=dll, create=True)):
            with self.assertRaises(OSError):
                recycle._windows(Path("Kitty.exe"))
            clsid, _, _, iid, _ = dll.CoCreateInstance.call_args.args
            self.assertEqual(str(UUID(bytes_le=bytes(clsid))), "3ad05575-8857-4850-9277-11b85bdb8e09")
            self.assertEqual(str(UUID(bytes_le=bytes(iid))), "947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8")
            dll.SHCreateItemFromParsingName.assert_not_called()
            dll.CoUninitialize.assert_called_once_with()
            dll.GetDriveTypeW.return_value = 4
            with self.assertRaises(OSError):
                recycle._windows(Path("Kitty.exe"))
            dll.CoCreateInstance.assert_called_once()
