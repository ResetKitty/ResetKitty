"""Exercise a sealed macOS app in a temporary directory without invoking Finder."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest
from unittest.mock import patch

from resetkitty import app, inventory, recycle


RESOURCES = "Contents/Resources/"
APP = RESOURCES + "resetkitty/"
LAUNCHER = "Contents/MacOS/ResetKitty"


def fixture():
    key = APP + "inventory.py"
    source = Path(inventory.__file__).read_bytes()
    data = {LAUNCHER: b"executable", APP + "app.py": b"app", key: source,
            APP + "README.md": b"readme", "Contents/Info.plist": b"plist"}
    hashes = {name: hashlib.sha256(value).hexdigest() for name, value in data.items()}
    data[key] = inventory.seal(hashes, key, source)
    hashes[key] = hashlib.sha256(data[key]).hexdigest()
    data[RESOURCES + inventory.LIST] = inventory.manifest(hashes)
    return data


@contextmanager
def bundle():
    with TemporaryDirectory() as folder:
        user = Path(folder).resolve() / "用户 kitty"
        root = user / "Applications/ResetKitty.app"
        here = root / APP
        for name, value in fixture().items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
        module = ModuleType("inventory")
        module.__file__ = str(here / "inventory.py")
        exec(compile(Path(module.__file__).read_bytes(), module.__file__, "exec"), module.__dict__)
        # The native launcher runs app.py as a script, with no portable home override.
        with (patch.dict(os.environ, {"RESETKITTY_LAUNCHER": str(root / LAUNCHER)}, clear=True),
              patch.object(Path, "home", return_value=user),
              patch.object(sys, "platform", "darwin"),
              patch.object(sys, "executable", str(root / LAUNCHER)),
              patch.object(sys.modules["__main__"], "__file__", str(here / "app.py"), create=True),
              patch.object(app, "__package__", None), patch.object(app, "HERE", here),
              patch.object(recycle, "inventory", module), patch.object(recycle, "HERE", here)):
            yield root, user / "Library/Application Support/ResetKitty"


class MacBundleTests(unittest.TestCase):
    def test_only_app_is_selected_and_settings_live_outside_it(self):
        with bundle() as (root, home):
            self.assertEqual(app.state_folder(), home)
            self.assertFalse(home.is_relative_to(root))
            sibling = root.parent / "keep.txt"
            sibling.write_bytes(b"keep")
            home.mkdir(parents=True)
            settings = home / "options.json"
            settings.write_bytes(b"{}")
            self.assertEqual(recycle.portable(home), root)
            self.assertIsNone(recycle.portable(root / ".resetkitty"))
            # Simulate a successful Finder move entirely inside the fixture.
            with (patch.object(os, "chdir") as chdir,
                  patch.object(recycle, "_mac", side_effect=lambda p: p.rename(root.parent / "Trash")) as move):
                self.assertFalse(recycle.finish(home, root))
                self.assertEqual(settings.read_bytes(), b"{}")
                settings.unlink()
                home.rmdir()
                self.assertFalse(recycle.finish(home, root.parent))
                move.assert_not_called()
                self.assertTrue(recycle.finish(home, root))
                move.assert_called_once_with(root)
                chdir.assert_called_once_with(root.parent)
            self.assertEqual(sibling.read_bytes(), b"keep")

    def test_foreign_files_block_selection_and_recheck_after_approval(self):
        with bundle() as (root, home), patch.object(recycle, "_mac") as move:
            approved = recycle.portable(home)
            self.assertEqual(approved, root)
            for path in (root / "notes.txt", root / APP / "other.py", root / ".resetkitty"):
                with self.subTest(path=path):
                    if path.name == ".resetkitty":
                        path.mkdir()
                    else:
                        path.write_bytes(b"unlisted")
                    self.assertIsNone(recycle.portable(home))
                    self.assertFalse(recycle.finish(home, approved))
                    move.assert_not_called()
                    if path.is_dir():
                        path.rmdir()
                    else:
                        path.unlink()
            self.assertEqual(recycle.portable(home), root)

    def test_bundle_must_be_the_running_copy(self):
        with bundle() as (root, home):
            with patch.object(sys, "executable", str(root.parent / "python")):
                self.assertIsNone(recycle.portable(home))
            with patch.object(sys.modules["__main__"], "__file__", str(root.parent / "app.py")):
                self.assertIsNone(recycle.portable(home))
            with patch.dict(os.environ, {"RESETKITTY_HOME": str(root.parent)}):
                self.assertIsNone(recycle.portable(home))
            self.assertEqual(recycle.portable(home), root)


if __name__ == "__main__":
    unittest.main()
