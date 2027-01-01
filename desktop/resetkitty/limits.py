"""Read the current CLI account's Codex counters over a private stdio pipe."""

import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import threading
import time


_TIMEOUT = 30
_APPLICATIONS = Path("/Applications")
_SYSTEM_CLI_DIRS = (Path("/usr/local/bin"), Path("/opt/homebrew/bin"))


def _platform():
    # Avoid shell-based platform detection while listing possible installations.
    if hasattr(os, "uname"):
        machine = os.uname().machine
    else:
        machine = os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE", "")
    return Path.home(), sys.platform, machine


def _local(path):
    if not path.is_absolute() or ".." in path.parts:
        return False
    if os.name == "nt":  # No UNC shares, device namespaces or alternate streams.
        return bool(re.fullmatch("[a-zA-Z]:", path.drive)) and ":" not in str(path)[2:]
    return True


def _safe(path, directory=False):
    """Check the whole installation path without traversing symlinks or junctions."""
    if not _local(path):
        return False
    try:
        for item in (*reversed(path.parents), path):
            details = item.lstat()
            if stat.S_ISLNK(details.st_mode) or getattr(details, "st_file_attributes", 0) & 0x400:
                return False
            if os.name == "posix":
                if details.st_uid not in (0, os.geteuid()) or details.st_mode & stat.S_IWOTH:
                    return False
                if (details.st_mode & stat.S_IWGRP and details.st_gid != os.getegid()
                        and not (sys.platform == "darwin" and details.st_gid == 80)):
                    return False
        return stat.S_ISDIR(details.st_mode) if directory else stat.S_ISREG(details.st_mode)
    except (OSError, ValueError):
        return False


def _path_cli():
    """Prefer the same CLI as the shell, including trusted PATH launchers."""
    name = "codex.exe" if os.name == "nt" else "codex"
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or not _local(Path(entry)):
            continue
        path = Path(entry) / name
        try:
            # Official npm launchers are often symlinks to @openai/codex/bin/codex.js.
            if not _safe(path.parent, directory=True):
                continue
            target = path.resolve(strict=True) if os.name == "posix" else path
            if _safe(target) and os.access(path, os.X_OK):
                return str(path)
        except (OSError, ValueError, RuntimeError):
            continue
    # Desktop sessions need not inherit the login shell's PATH. Check only
    # standalone native installs here. App and IDE clients remain opt-in.
    try:
        home, system, _ = _platform()
        for path in _standalone(home, system):
            if _native(path, system):
                return str(path)
        return _installed_release(home, system)
    except (OSError, RuntimeError, ValueError):
        return None


def _native(path, system):
    if not _safe(path) or not os.access(path, os.X_OK):
        return False
    try:
        if path.stat().st_nlink != 1:
            return False
        with path.open("rb") as stream:
            header = stream.read(4)
    except OSError:
        return False
    if system == "win32":
        return header.startswith(b"MZ")
    if system == "darwin":
        return header in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf")
    return header == b"\x7fELF"


def _standalone(home, system):
    name = "codex.exe" if system == "win32" else "codex"
    for folder in (home / ".local/bin", home / "bin"):
        yield folder / name
    if system == "win32":
        yield home / "AppData/Local/Programs/OpenAI/Codex/bin" / name
    else:
        for folder in _SYSTEM_CLI_DIRS:
            yield folder / name


def _installed_release(home, system):
    """Resolve the CLI installer's current version, without running a shell."""
    root = home / ".codex/packages/app-server-daemon"
    current = root / "current"
    if not _safe(root, directory=True):
        return None
    # The installer atomically switches this one link when updating. Do not
    # accept a link outside releases/, search old builds, or follow more links.
    if system != "win32" and current.is_symlink():
        current = root / os.readlink(current)
        if current.parent != root / "releases":
            return None
    path = current / "bin" / ("codex.exe" if system == "win32" else "codex")
    return str(path) if _native(path, system) else None


def _matching(root, pattern):
    if _safe(root, directory=True):
        try:
            for entry in root.iterdir():
                if re.fullmatch(pattern, entry.name):
                    yield entry
        except OSError:
            return


def _official_extension(folder):
    manifest = folder / "package.json"
    if not _safe(manifest):
        return False
    try:
        details = manifest.stat()
        if details.st_nlink != 1 or details.st_size > 1024 * 1024:
            return False
        package = json.loads(manifest.read_bytes())
        return (isinstance(package, dict) and package.get("name") == "chatgpt"
                and str(package.get("publisher")).lower() == "openai")
    except (OSError, ValueError, RecursionError):
        return False


def _locations(home, system, machine):
    """Known installation layouts only. Never probe credentials or session files."""
    cpu = {"arm64": "aarch64", "aarch64": "aarch64", "amd64": "x86_64",
           "x86_64": "x86_64"}.get(machine.lower())
    target = {"linux": "linux", "darwin": "macos", "win32": "windows"}.get(system)
    if not cpu or not target:
        return
    arch = "arm64" if cpu == "aarch64" else "x64"
    exe = "codex.exe" if system == "win32" else "codex"
    if system == "darwin":
        for folder in (_APPLICATIONS, home / "Applications"):
            yield "ChatGPT app", folder / "ChatGPT.app/Contents/Resources/codex"
            yield "Codex app", folder / "Codex.app/Contents/Resources/codex"
    if system == "win32":
        # The app can put its CLI in a per-user, versioned directory.
        # Do not enumerate or try to launch MSIX internals in WindowsApps.
        local = home / "AppData/Local"
        folder = local / "OpenAI/Codex/bin"
        yield "Codex app", folder / exe
        for build in _matching(folder, r"[0-9a-fA-F]{8,128}"):
            yield "Codex app", build / exe
        npm = home / "AppData/Roaming/npm/node_modules/@openai/codex/node_modules/@openai"
        base = npm / ("codex-win32-" + arch) / "vendor" / (cpu + "-pc-windows-msvc")
        for name in ("bin", "codex"):
            yield "Codex CLI (npm)", base / name / exe
    for path in _standalone(home, system):
        yield "Codex CLI", path
    # VS Code identifies packages by darwin-arm64 / linux-x64 / win32-x64,
    # but the native binary directories use macos-aarch64 / linux-x86_64 /
    # windows-x86_64. Universal installs may omit the package suffix.
    extension = rf"(?ai:openai\.chatgpt)-[0-9]+\.[0-9]+\.[0-9]+(?:-{system}-{arch})?"
    # Server extensions are considered only on this very machine, never via
    # a connection to a remote host, a WSL share or a workspace path.
    roots = ((".vscode", "VS Code"), (".vscode-insiders", "VS Code Insiders"),
             (".vscode-server", "VS Code Server"), (".vscode-server-insiders", "VS Code Server Insiders"))
    for parent, label in roots:
        for folder in _matching(home / parent / "extensions", extension):
            if _official_extension(folder):
                yield label, folder / "bin" / (target + "-" + cpu) / exe


def candidates():
    """Return (label, absolute path) choices. Discovery never starts any process.

    Layout and file checks are not a publisher signature. The UI must show the
    selected path and obtain an explicit choice before using a bundled client.
    """
    try:
        home, system, machine = _platform()
    except (RuntimeError, OSError):
        return []
    return [(label, str(path)) for label, path in _locations(home, system, machine)
            if _native(path, system)]


def _file_identity(path):
    """Compare aliases of a local file without starting it or reading its content."""
    try:
        details = os.stat(path)
        if details.st_ino:
            return details.st_dev, details.st_ino
    except OSError:
        pass
    return os.path.normcase(os.path.realpath(path))


def detect() -> tuple[str | None, list[tuple[str, str]]]:
    """Report the automatic CLI and distinct choices requiring consent.

    Even a single alternative is only a suggestion. No client gets started, and
    no choice is persisted or carried over to a subsequent read_limits() call.
    """
    cli = _path_cli()
    seen = {_file_identity(cli)} if cli else set()
    choices = []
    for label, path in candidates():
        identity = _file_identity(path)
        if identity not in seen:
            choices.append((label, path))
            seen.add(identity)
    return cli, choices


class Windows(dict):
    """Only windows are mapping entries. Optional metadata stays in memory."""
    __slots__ = ("account_id", "allowed", "credit_count", "expiries")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.account_id = self.allowed = self.credit_count = None
        self.expiries = ()


def _metadata(windows, result, now):
    account = result.get("accountId")
    if isinstance(account, str) and account.strip() and len(account) <= 512:
        windows.account_id = account
    allowed = result.get("ordinaryUsageAllowed")
    if type(allowed) is bool:
        windows.allowed = allowed

    summary = result.get("rateLimitResetCredits")
    if not isinstance(summary, dict):
        return
    count = summary.get("availableCount")
    if type(count) is not int or not 0 <= count < 2**63:
        return
    # Detail rows can be capped or missing. Never infer a total from them.
    windows.credit_count = count
    rows = summary.get("credits")
    if not count or not isinstance(rows, list):
        return
    expiries = []
    seen = set()
    for row in rows:
        if (not isinstance(row, dict) or row.get("status") != "available"
                or row.get("resetType") != "codexRateLimits"):
            continue
        ident, expiry = row.get("id"), row.get("expiresAt")
        if (not isinstance(ident, str) or not ident.strip() or ident in seen
                or type(expiry) is not int or not now < expiry <= 253402300799):
            continue
        seen.add(ident)
        expiries.append(expiry)
    if len(expiries) <= count:
        windows.expiries = tuple(sorted(expiries))


def _windows(result, now=None):
    # https://learn.chatgpt.com/docs/app-server#6-rate-limits-chatgpt
    windows = Windows()
    buckets = result.get("rateLimitsByLimitId")
    if buckets:
        bucket = buckets.get("codex") if isinstance(buckets, dict) else None
    else:
        # Old CLI versions could send only a single, unnamed default bucket.
        bucket = result.get("rateLimits")
        if (isinstance(bucket, dict) and bucket.get("limitId") is None
                and bucket.get("limitName") not in (None, "", "Codex", "codex")):
            return windows
    if not isinstance(bucket, dict) or bucket.get("limitId") not in (None, "codex"):
        return windows

    _metadata(windows, result, time.time() if now is None else now)
    for name in ("primary", "secondary"):
        window = bucket.get(name)
        if not isinstance(window, dict):
            continue
        used = window.get("usedPercent")
        minutes = window.get("windowDurationMins")
        resets = window.get("resetsAt")
        if (type(used) is int and 0 <= used <= 100
                and type(minutes) is int and minutes > 0
                and type(resets) is int and 0 < resets <= 253402300799):
            windows[name] = {"used": used, "minutes": minutes, "resets": resets}
    return windows


def _exchange(proc, replies):
    def send(message):
        proc.stdin.write(json.dumps(message).encode("utf-8") + b"\n")
        proc.stdin.flush()

    def receive(request_id):
        while True:
            line = proc.stdout.readline(1024 * 1024)
            if not line.endswith(b"\n"):
                raise ValueError
            message = json.loads(line)
            if "method" in message or message.get("id") != request_id:
                continue  # unsolicited notification or server request
            if "error" in message or not isinstance(message.get("result"), dict):
                raise ValueError
            return message["result"]

    try:
        with proc.stdout:
            info = {"name": "resetkitty", "title": "Reset Kitty", "version": "1.8.7"}
            send({"method": "initialize", "id": 1, "params": {"clientInfo": info}})
            receive(1)
            send({"method": "initialized", "params": {}})
            send({"method": "account/rateLimits/read", "id": 2})
            replies.append(_windows(receive(2)))
    except (OSError, ValueError, TypeError, AttributeError, RecursionError):
        # Never propagate a server payload, even on malformed JSON or RPC errors.
        return


def _stop(proc):
    try:
        proc.stdin.close()  # EOF asks app-server to stop normally.
    except OSError:
        pass
    try:
        proc.wait(timeout=0.7)
    except subprocess.TimeoutExpired:
        if os.name == "posix":
            # A CLI launcher can have a separate native app-server child.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            proc.kill()
        proc.wait(timeout=1)


def manual_file(value):
    """Validate an explicit local executable without running it or resolving links."""
    if not isinstance(value, (str, Path)):
        return None
    raw = str(value).strip()
    if raw.startswith('"') and raw.endswith('"'):
        raw = raw[1:-1]
    if (not raw or len(raw) > 4096 or raw.startswith(('//', '\\\\'))
            or any(ord(ch) < 32 or ch in '\x7f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069' for ch in raw)):
        return None
    path = Path(raw)
    expected = "codex.exe" if os.name == "nt" else "codex"
    if not _local(path) or os.path.normcase(path.name) != expected:
        return None
    if not _native(path, sys.platform):
        return None
    try:
        item = path.lstat()
        if not stat.S_ISREG(item.st_mode):
            return None
        return (str(path), item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns, item.st_ctime_ns)
    except (OSError, ValueError):
        return None


def read_limits(executable=None, *, approval=None):
    """Use the automatic CLI or an explicitly selected and revalidated candidate."""
    if approval is not None:
        # No fallback to PATH or another account if this particular file changes.
        identity = manual_file(executable)
        cli = identity[0] if identity and identity == approval else None
    elif executable is None:
        cli = _path_cli()
    elif isinstance(executable, (str, Path)):
        cli = next((path for _, path in candidates() if path == str(executable)), None)
    else:
        cli = None
    if not cli:
        raise RuntimeError("missing")
    replies = []
    try:
        proc = subprocess.Popen(
            [cli, "app-server", "--listen", "stdio://"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            # Do not start app-server inside an arbitrary downloaded project.
            cwd=Path.home(),
            start_new_session=os.name == "posix",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        # A blocking pipe read cannot be selected with select() on Windows.
        worker = threading.Thread(target=_exchange, args=(proc, replies), daemon=True)
        try:
            worker.start()
            worker.join(_TIMEOUT)
            if worker.is_alive() or not replies or not replies[0]:
                raise RuntimeError("unavailable")
        finally:
            _stop(proc)
            if worker.is_alive():
                worker.join(0.2)
    except FileNotFoundError:
        raise RuntimeError("missing") from None
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError("unavailable") from None
    return replies[0]
