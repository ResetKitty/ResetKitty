"""Rebuild the portable Windows x64 ZIP on x86_64 Linux with Python 3.10+, curl and zstd.

    python3 -B packaging/windows/build.py

First run downloads and checks the pinned toolchain and runtime under build/windows.
The full distribution supplies the upstream license files omitted by install_only.
"""
from pathlib import Path
import hashlib
import json
import os
import struct
import subprocess
import sys
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
WORK = PROJECT / "build/windows"
APP = PROJECT / "resetkitty"
sys.path.insert(0, str(PROJECT))
from resetkitty import inventory
RELEASE = PROJECT / "release/ResetKitty-Windows-x64.zip"
PBS = ("https://releases.astral.sh/github/python-build-standalone/releases/download/"
       "20261215/cpython-3.13.18%2B20261215-x86_64-pc-windows-msvc-")
FILES = {
    "runtime.tar.gz": (PBS + "install_only_stripped.tar.gz",
                       "8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932"),
    "full.tar.zst": (PBS + "pgo-full.tar.zst",
                     "3a46491073f9dfbd0174fc62cba52e0432e17becc531a5cb8e3502e9000540d8"),
    "zig.whl": ("https://files.pythonhosted.org/packages/9d/ef/"
                "494f128ea7ec3345850bbd75d2cb7b987006fb5601c37543e8fa83e5e3d4/"
                "ziglang-0.14.1-py3-none-manylinux_2_12_x86_64.manylinux2010_x86_64.musllinux_1_1_x86_64.whl",
                "6eb9d4d759b292c83810dbee2e9e8e3fbfbf01d864e6e9811bae711fd74e1c2f"),
}


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1 << 20), b""):
            sha.update(part)
    return sha.hexdigest()


def fetch():
    for name, (url, expected) in FILES.items():
        path = WORK / name
        if path.is_file() and digest(path) == expected:
            continue
        part = WORK / (name + ".part")
        subprocess.run(["curl", "-q", "--proto", "=https", "-fSL", "--retry", "2",
                        "--max-time", "300", url, "-o", part], check=True)
        if digest(part) != expected:
            raise ValueError("SHA-256 mismatch: " + name)
        part.replace(path)


def launcher():
    zig = WORK / "zig-sdk/ziglang/zig"
    if not zig.is_file():
        with zipfile.ZipFile(WORK / "zig.whl") as wheel:
            wheel.extractall(WORK / "zig-sdk")
        zig.chmod(0o700)
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(WORK / "zig-global"),
               ZIG_LOCAL_CACHE_DIR=str(WORK / "zig-local"), TMPDIR=str(WORK),
               TEMP=str(WORK), TMP=str(WORK))
    (WORK / "launcher.rc").write_text(
        '1 ICON "../../resetkitty/icon.ico"\n1 24 "../../packaging/windows/launcher.manifest"\n',
        encoding="ascii")
    for cmd in (
        ["rc", "/fo", "launcher.res", "launcher.rc"],
        ["cc", "-target", "x86_64-windows-gnu", "-nostdlib", "-Wl,--entry,WinMainCRTStartup",
         "-isystem", "zig-sdk/ziglang/lib/libc/include/any-windows-any",
         "-fno-stack-protector", "-Os", "-s", "-Wl,--subsystem,windows",
         "../../packaging/windows/launcher.c", "launcher.res", "-lkernel32", "-lshell32",
         "-luser32", "-o", "ResetKitty.exe"]):
        subprocess.run([zig, *cmd], cwd=WORK, check=True, env=env)
    image = (WORK / "ResetKitty.exe").read_bytes()
    pe = struct.unpack_from("<I", image, 60)[0]
    if (image[pe:pe + 6] != b"PE\0\0\x64\x86" or
            struct.unpack_from("<H", image, pe + 24 + 68)[0] != 2):
        raise ValueError("Expected a Windows x64 GUI executable")


def include(path):
    if path in {"LICENSE.txt", "python313.dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll"}:
        return True
    if path.startswith("DLLs/"):
        return (path.endswith((".pyd", ".dll")) and not path.startswith(("DLLs/_test", "DLLs/_ctypes_test",
               "DLLs/sqlite3", "DLLs/_sqlite3")))
    if path.startswith("tcl/"):
        return (path.startswith(("tcl/tcl8.6/", "tcl/tk8.6/", "tcl/tcl8/")) and
                ("/demos/" not in path or path.endswith("license.terms")))
    if path.startswith("Lib/"):
        return (path.endswith(".py") and "__pycache__" not in path and path.split("/")[1] not in
                {"site-packages", "ensurepip", "idlelib", "venv", "test", "turtledemo", "sqlite3"})
    return False


def runtime():
    with tarfile.open(WORK / "runtime.tar.gz", "r|gz") as tar:
        for member in tar:
            if member.isfile() and member.name.startswith("python/"):
                name = member.name[7:]
                if include(name):
                    yield "runtime/" + name, tar.extractfile(member).read()
    with subprocess.Popen(["zstd", "-dcq", WORK / "full.tar.zst"], stdout=subprocess.PIPE) as proc:
        with proc.stdout, tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            for member in tar:
                if member.isfile() and member.name.startswith("python/licenses/"):
                    yield "runtime/" + member.name[7:], tar.extractfile(member).read()
        if proc.wait():
            raise RuntimeError("Reading upstream notices failed")
    yield "runtime/python313._pth", b".\r\nDLLs\r\nLib\r\n"
    yield "runtime/ORIGIN.txt", (
        "Portable subset of CPython 3.13.18 from Astral Python Build Standalone.\r\n"
        "Python development files, pip, tests and unused components omitted.\r\n"
        "https://github.com/astral-sh/python-build-standalone/releases/tag/20261215\r\n"
        + "\r\n".join(f"{sha}  {url}" for url, sha in list(FILES.values())[:2]) + "\r\n"
    ).encode("ascii")


def application():
    for path in sorted(APP.rglob("*")):
        rel = path.relative_to(APP)
        if (path.is_symlink() or not path.is_file() or
                any(p.startswith(".") or p == "__pycache__" for p in rel.parts) or
                path.name.lower() in {"options.json", "state.json", "settings.json", "config.json"}):
            continue
        if path.name in {"origin.txt", "README.md"} or path.suffix in {".py", ".png", ".gif", ".ico", ".json"}:
            if path.suffix == ".json" and path.name != "sprites.json":
                raise ValueError("Check unexpected JSON before including it: " + str(rel))
            data = path.read_bytes()
            if path.suffix == ".py":
                compile(data, str(rel), "exec")
            elif path.suffix == ".json":
                json.loads(data)
            yield "resetkitty/" + rel.as_posix(), data


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    RELEASE.parent.mkdir(exist_ok=True)
    fetch()
    launcher()
    temp = WORK / "package.zip"
    with zipfile.ZipFile(temp, "w") as archive:
        hashes = {}
        module = "resetkitty/inventory.py"
        def add(name, data):
            if name in hashes:
                raise ValueError("Duplicate asset: " + name)
            if name != inventory.LIST:
                hashes[name] = hashlib.sha256(data).hexdigest()
            entry = zipfile.ZipInfo("ResetKitty/" + name, (2026, 12, 15, 0, 0, 0))
            entry.create_system = 0
            entry.external_attr = 0x20
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        add("ResetKitty.exe", (WORK / "ResetKitty.exe").read_bytes())
        assets = dict(application())
        source = assets.pop(module)
        for name, data in assets.items():
            add(name, data)
        for name, data in runtime():
            add(name, data)
        add(module, inventory.seal({**hashes, module: ""}, module, source))
        add(inventory.LIST, inventory.manifest(hashes))
    with zipfile.ZipFile(temp) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP verification failed")
        for item in ("resetkitty/app.py", "resetkitty/origin.txt", "resetkitty/icon.ico", "resetkitty/sprites.json",
                     "runtime/DLLs/_tkinter.pyd", "runtime/tcl/tcl8.6/init.tcl", "runtime/tcl/tk8.6/tk.tcl",
                     "runtime/licenses/LICENSE.openssl-3.txt", "runtime/LICENSE.txt", "runtime/python313.dll"):
            z.getinfo("ResetKitty/" + item)
    temp.replace(RELEASE)
    print(f"{RELEASE.name}   {RELEASE.stat().st_size:,} bytes   SHA-256 {digest(RELEASE)}")


if __name__ == "__main__":
    main()
