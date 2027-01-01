"""Check a portable installation before offering to move it to the trash.

The packager embeds a digest of the file list with this module's marker empty.
This detects changes to the list itself. It is not a publisher signature.
"""
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

_SEAL = ""
LIST = "ResetKitty.files"
_MARKER = b'_SEAL = ' + b'""'
_LIMIT = 1024 * 1024
_STATE = {"options.json": _LIMIT, "options.tmp": _LIMIT, "instance.lock": 1, "raise": 0}


def manifest(hashes: dict[str, str]) -> bytes:
    """Canonical sha256sum text. Names are relative to the portable root."""
    lines = []
    seen = set()
    for name, digest in sorted(hashes.items()):
        parts = name.split("/")
        if (not re.fullmatch(r"[0-9a-f]{64}", digest) or name.casefold() in seen
                or parts[0].casefold() in {LIST.casefold(), ".resetkitty"}
                or any(not p or p.endswith((".", " ")) or not p.isprintable() for p in parts)
                or "\\" in name or ":" in name or len(parts) > 64):
            raise ValueError("Invalid inventory entry")
        seen.add(name.casefold())
        lines.append(digest + "  " + name + "\n")
    data = "".join(lines).encode("utf-8")
    if not 0 < len(data) <= _LIMIT:
        raise ValueError("Invalid inventory size")
    return data


def seal(hashes: dict[str, str], key: str, source: bytes) -> bytes:
    """Bind the portable inventory module to the exact build, avoiding a self-reference."""
    if key not in hashes or source.count(_MARKER) != 1:
        raise ValueError("Missing or previously sealed inventory module")
    normalized = dict(hashes)
    normalized[key] = hashlib.sha256(source).hexdigest()
    digest = hashlib.sha256(manifest(normalized)).hexdigest().encode("ascii")
    return source.replace(_MARKER, _MARKER[:-1] + digest + b'"')


def _plain(info):
    return not (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _file(path, device, *, content=False):
    """Check the opened descriptor too. Do not follow links or block on a FIFO."""
    info = path.lstat()
    if (not _plain(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_dev != device or (content and info.st_size > _LIMIT)):
        raise ValueError("Unexpected file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb") as f:
        if not os.path.samestat(info, os.fstat(f.fileno())):
            raise ValueError("File changed")
        if content:
            result = f.read(_LIMIT + 1)
        else:
            sha = hashlib.sha256()
            for block in iter(lambda: f.read(256 * 1024), b""):
                sha.update(block)
            result = sha.hexdigest()
    if _identity(info) != _identity(path.lstat()):
        raise ValueError("File changed")
    return result


def single_file():
    """Identify the running PyInstaller executable independently of the launcher variable."""
    if not getattr(sys, "frozen", False) or sys.platform not in ("linux", "win32"):
        return None
    try:
        path = Path(sys.executable)
        runtime = Path(sys._MEIPASS)
        if (not path.is_absolute() or path.anchor.startswith(("//", "\\\\"))
                or path.resolve(strict=True) != path or path.is_relative_to(runtime)
                or Path(__file__).parent != runtime / "resetkitty"
                or Path(sys.modules["__main__"].__file__) != runtime / "single.py"
                or any(not _plain(parent.lstat()) for parent in path.parents)):
            return None
        if sys.platform == "linux" and not path.samefile("/proc/self/exe"):
            return None
        if sys.platform == "win32" and path.suffix.lower() != ".exe":
            return None
        info = path.lstat()
        return path, _identity(info), _file(path, info.st_dev)
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
        return None


def _layout(root, here, bundle=False):
    if sys.platform == "darwin":
        base = root / "Contents" if bundle else root / "ResetKitty.app/Contents"
        launcher = base / "MacOS/ResetKitty"
        app = base / "Resources/resetkitty"
        executable = launcher
    elif sys.platform in ("win32", "linux"):
        app = root / "resetkitty"
        if sys.platform == "win32":
            executable = launcher = root / "ResetKitty.exe"
        else:
            launcher = root / "ResetKitty"
            executable = root / "runtime/bin/python3.12"
    else:
        raise ValueError("Unsupported platform")
    if (app != here or Path(__file__) != app / "inventory.py"
            or Path(os.environ["RESETKITTY_LAUNCHER"]) != launcher
            or Path(sys.executable) != executable
            or Path(getattr(sys.modules["__main__"], "__file__", "")) != app / "app.py"):
        raise ValueError("Not launched from this package")
    return {p.relative_to(root).as_posix() for p in (launcher, executable, app / "app.py")}


def _inventory(root, key, device, listing):
    raw = _file(root / listing, device, content=True)
    entries = dict((s[66:], s[:64]) for s in raw.decode("utf-8").splitlines())
    if manifest(entries) != raw:
        raise ValueError("Malformed inventory")
    module = _file(root / key, device, content=True)
    marker = _MARKER[:-1] + _SEAL.encode("ascii") + b'"'
    if (hashlib.sha256(module).hexdigest() != entries[key] or marker not in module or
            seal(entries, key, module.replace(marker, _MARKER)) != module):
        raise ValueError("Inventory mismatch")
    # The list never contains itself, but it must still exist unchanged at scan time.
    entries[listing] = hashlib.sha256(raw).hexdigest()
    return entries


def _scan(root, entries, device, bundle=False):
    """Never open a file based on an untrusted inventory path."""
    directories = set() if bundle else {".resetkitty"}
    for name in entries:
        parts = name.split("/")
        directories.update("/".join(parts[:i]) for i in range(1, len(parts)))
    pending = [root]
    seen = {}
    while pending:
        directory = pending.pop()
        before = directory.lstat()
        if (not _plain(before) or not stat.S_ISDIR(before.st_mode)
                or before.st_dev != device or os.path.ismount(directory)):
            return False
        seen[directory] = _identity(before)
        for path in directory.iterdir():
            name = path.relative_to(root).as_posix()
            info = path.lstat()
            if not _plain(info) or info.st_dev != device:
                return False
            if stat.S_ISDIR(info.st_mode):
                if name not in directories:
                    return False
                pending.append(path)
            elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                return False
            elif directory == root / ".resetkitty":
                if info.st_size > _STATE.get(path.name, -1):
                    return False
            elif name not in entries or _file(path, device) != entries.pop(name):
                return False
            seen[path] = _identity(info)
    # A directory or file checked early may change while hashing other files.
    return not entries and all(_identity(p.lstat()) == value for p, value in seen.items())


def portable_root(here: Path, home: Path) -> Path | None:
    """A clean current portable root, or None. The settings folder may already be gone."""
    if not _SEAL or not sys.executable:
        return None
    try:
        bundle = sys.platform == "darwin" and not os.environ.get("RESETKITTY_HOME")
        if bundle:
            root = here.parents[2]
            listing = "Contents/Resources/" + LIST
            if root.suffix != ".app" or home.is_relative_to(root):
                return None
        else:
            root = home.parent
            listing = LIST
            if (home.name != ".resetkitty" or root.name != "ResetKitty"
                    or Path(os.environ["RESETKITTY_HOME"]) != root):
                return None
        if (not root.is_absolute() or root.anchor.startswith(("\\\\", "//")) or "AppTranslocation" in root.parts
                or root in (Path.home(), *Path.home().parents)
                or any(not _plain(p.lstat()) for p in (root, *root.parents))
                or root.resolve(strict=True) != root):
            return None
        required = _layout(root, here, bundle)
        for path in (here, *here.parents):
            if path == root:
                break
            if not _plain(path.lstat()):
                return None
        device = root.lstat().st_dev
        key = (here / "inventory.py").relative_to(root).as_posix()
        entries = _inventory(root, key, device, listing)
        if required <= entries.keys() and _scan(root, entries, device, bundle):
            return root
    except (OSError, ValueError, RuntimeError, KeyError, IndexError, TypeError, OverflowError):
        pass
    return None
