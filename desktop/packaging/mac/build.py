#!/usr/bin/env python3
"""From Linux x86-64 run python3 packaging/mac/build.py [arm64|x64]."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / "build/mac"
RELEASE = ROOT / "release"
SRC = ROOT / "resetkitty"
sys.path.insert(0, str(ROOT))
from resetkitty import inventory
BUNDLE = "ResetKitty.app/"
BASE = BUNDLE + "Contents/"
LIB = "Frameworks/python/lib/"
RES = "Resources/"
APP = RES + "resetkitty/"
LIST = BASE + RES + inventory.LIST
KEY = BASE + APP + "inventory.py"
# uv python list --all-platforms --all-arches --show-urls 3.12
# SHA-256 values from the 20260414 release SHA256SUMS and PyPI ziglang 0.13.0.
PBS = "https://releases.astral.sh/github/python-build-standalone/releases/download/20260414/"
VERSION = "cpython-3.12.13+20260414-"
ARCH = {
    "arm64": ("aarch64", "11.0", 0x100000c, "38f71c324ae14ee5ef844c62e06b6faa5ba3040c898b4c1d03b8b6e88794356b"),
    "x64": ("x86_64", "10.15", 0x1000007, "bf9e2eb4834272cae196e4a8473d48f15878114cedbc278fe53cd85ab28dc0ed"),
}
LICENSES = VERSION + "aarch64-apple-darwin-pgo+lto-full.tar.zst"
LICENSES_HASH = "612b1af85f33fe57351c0e8e40677c95d9ef63774c1f13ae8054c59c785a84ca"
ZIG = ("https://files.pythonhosted.org/packages/0c/b7/ecfdce6368cc3664d301f7f52db4fe1004aa7da7a12c4a9bf1de534ff6ab/"
       "ziglang-0.13.0-py3-none-manylinux_2_12_x86_64.manylinux2010_x86_64.musllinux_1_1_x86_64.whl")
ZIG_HASH = "3ce0c9f16547e5d61b32e0d226926e9a2552ef4b91fccf7ab5ea1a623a77824b"


def digest(path):
    with path.open("rb") as stream:
        hasher = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            hasher.update(block)
    return hasher.hexdigest()


def fetch(name, expected, url=None):
    path = CACHE / name
    if path.is_file() and digest(path) == expected:
        return path
    temp = path.with_suffix(".part")
    subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                    "--proto", "=https", "--proto-redir", "=https", "--retry", "2",
                    "--max-time", "180", "-o", temp, url or PBS + name.replace("+", "%2B")], check=True)
    if digest(temp) != expected:
        raise ValueError(f"Wrong SHA-256 for {name}")
    temp.replace(path)
    return path


def compiler():
    wheel = fetch("ziglang.whl", ZIG_HASH, ZIG)
    # Only the verified toolchain is executed. It never enters the release ZIP.
    with ZipFile(wheel) as archive:
        for file in archive.namelist():
            if file.startswith("ziglang/lib/") or file == "ziglang/zig":
                archive.extract(file, CACHE)
    exe = CACHE / "ziglang/zig"
    exe.chmod(0o755)
    return exe


def notices():
    path = fetch(LICENSES, LICENSES_HASH)
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        subprocess.run(["tar", "--zstd", "-xf", path, "-C", temp, "python/licenses"], check=True)
        return {RES + "licenses/" + f.name: f.read_bytes()
                for f in sorted((Path(temp) / "python/licenses").glob("LICENSE.*.txt")) if not f.is_symlink()}


def runtime(files, arch, work, cc):
    target, minimum, _, checksum = ARCH[arch]
    src = VERSION + target + "-apple-darwin-install_only_stripped.tar.gz"
    dist = fetch(src, checksum)
    skip = ("site-packages/", "config-3.12-darwin/", "idlelib/", "ensurepip/", "lib2to3/",
            "test/", "turtledemo/", "turtle.py", "pydoc_data/", "unittest/", "venv/")
    with tarfile.open(dist) as py:
        for member in py:
            if not member.isfile():
                continue
            path = member.name
            if path.startswith("python/include/") or path == "python/lib/libpython3.12.dylib":
                dst = work / path
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(py.extractfile(member).read())
            if not path.startswith("python/lib/"):
                continue
            rel = path[len("python/lib/"):]
            if rel.startswith("python3.12/site-packages/pip/_vendor/certifi/"):
                if rel.endswith("cacert.pem"):
                    files[RES + "cacert.pem"] = py.extractfile(member).read()
                elif rel.endswith("/LICENSE"):
                    files[RES + "licenses/LICENSE.certifi.txt"] = py.extractfile(member).read()
            if rel.startswith("python3.12/"):
                item = rel[len("python3.12/"):]
                if item.startswith(skip) or item.endswith((".pyc", ".pyo", ".a")):
                    continue
                if item.startswith("lib-dynload/") and "_tkinter." not in item:
                    continue
            elif rel.startswith("tk9.0/demos/"):
                if rel.endswith("license.terms"):
                    files[RES + "licenses/LICENSE.tk.txt"] = py.extractfile(member).read()
                continue
            elif not (rel in {"libpython3.12.dylib", "libtcl9.0.dylib", "libtcl9tk9.0.dylib"}
                      or rel.startswith(("tcl9.0/", "tk9.0/", "tcl9/"))):
                continue
            files[LIB + rel] = py.extractfile(member).read()
    exe = work / "ResetKitty"
    subprocess.run([cc, "cc", "-target", f"{target}-macos.{minimum}", "-Os", "-s", "-fno-ident",
                    "-I" + str(work / "python/include/python3.12"), HERE / "launcher.c",
                    "-L" + str(work / "python/lib"), "-lpython3.12",
                    "-Wl,-rpath,@executable_path/../Frameworks/python/lib", "-o", exe],
                   check=True, cwd=work, env=dict(os.environ, TMPDIR=str(CACHE),
                   ZIG_GLOBAL_CACHE_DIR=str(CACHE / "zig-global"), ZIG_LOCAL_CACHE_DIR=str(CACHE / "zig-local")))
    files["MacOS/ResetKitty"] = exe.read_bytes()
    files[RES + "licenses/runtime.txt"] = (
        "ResetKitty uses an unmodified CPython, Tcl and Tk runtime with a subset of the standard library.\n"
        f"{PBS}{src.replace('+', '%2B')}\nSHA-256 {checksum}\n"
        "CA certificates are from the runtime's bundled certifi distribution.\n"
    ).encode()


def assets():
    files = {}
    for f in sorted(SRC.iterdir()):
        # JSON is an explicit resource list. Never copy settings or runtime state.
        if (not f.is_symlink() and f.is_file() and not f.name.startswith(".")
                and (f.name in ("origin.txt", "README.md", "sprites.json")
                     or f.suffix.lower() in (".py", ".gif", ".png", ".ico"))):
            files[APP + f.name] = f.read_bytes()
    origin = files[APP + "origin.txt"].decode("ascii").strip()
    if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}|https://[A-Za-z0-9.-]+(?::[0-9]{1,5})?", origin):
        raise ValueError("Invalid packaged origin")
    for name, data in files.items():
        if name.endswith(".py"):
            compile(data, name, "exec")
        elif name.endswith(".json"):
            json.loads(data)
    # Reuse the original PNG streams for 1024px and 256px ICNS slots.
    png = files[APP + "icon.png"]
    ico = files[APP + "icon.ico"]
    size, offset = struct.unpack_from("<II", ico, 14)
    small = ico[offset:offset + size]
    parts = []
    for tag, image, width in [(b"ic08", small, 256), (b"ic10", png, 1024)]:
        if not image.startswith(b"\x89PNG\r\n\x1a\n") or struct.unpack_from(">II", image, 16) != (width, width):
            raise ValueError("Expected square PNG icon in " + tag.decode())
        parts.append(struct.pack(">4sI", tag, 8 + len(image)) + image)
    payload = b"".join(parts)
    files[RES + "ResetKitty.icns"] = struct.pack(">4sI", b"icns", 8 + len(payload)) + payload
    return files


def macho(data, cpu):
    if struct.unpack_from("<II", data) != (0xfeedfacf, cpu):
        raise ValueError("Wrong Mach-O architecture")
    position = 32
    paths = []
    for _ in range(struct.unpack_from("<I", data, 16)[0]):
        cmd, size = struct.unpack_from("<II", data, position)
        if cmd in (0xc, 0x8000001c, 0x80000018):
            offset = struct.unpack_from("<I", data, position + 8)[0]
            paths.append(data[position + offset:position + size].split(b"\0")[0].decode())
        position += size
    return paths


def verify(path, arch):
    required = ["MacOS/ResetKitty", "Info.plist", APP + "app.py", APP + "origin.txt",
                APP + "inventory.py", APP + "recycle.py", APP + "README.md",
                RES + "cacert.pem", RES + "licenses/LICENSE.tcl.txt", RES + "licenses/LICENSE.tk.txt",
                LIB + "python3.12/LICENSE.txt", LIB + "python3.12/encodings/__init__.py",
                LIB + "tcl9.0/init.tcl", LIB + "tk9.0/tk.tcl", LIB + "python3.12/tkinter/__init__.py"]
    with ZipFile(path) as archive:
        members = set(archive.namelist())
        if archive.testzip() or not all(BASE + item in members for item in required):
            raise ValueError("Corrupt or incomplete ZIP")
        if len(members) != len(archive.infolist()):
            raise ValueError("Duplicate archive entry")
        for entry in archive.infolist():
            name = entry.filename
            if (not name.startswith(BASE) or ".." in PurePosixPath(name).parts
                    or name.endswith((".pyc", ".pyo")) or not stat.S_ISREG(entry.external_attr >> 16)):
                raise ValueError(name)
            if name.endswith((".dylib", ".so", "/MacOS/ResetKitty")):
                if not entry.external_attr >> 16 & 0o111:
                    raise ValueError("Missing executable mode")
                deps = macho(archive.read(entry), ARCH[arch][2])
                for dep in deps:
                    if dep.startswith("@rpath/") and BASE + LIB + dep[7:] in members:
                        continue
                    if not (dep.startswith(("/usr/lib/", "/System/Library/"))
                            or dep in ("@loader_path/../..", "@executable_path/../Frameworks/python/lib")):
                        raise ValueError(f"Unexpected dependency {dep}")
        hashes = {name.removeprefix(BUNDLE): hashlib.sha256(archive.read(name)).hexdigest()
                  for name in members if name != LIST}
        if LIST not in members or archive.read(LIST) != inventory.manifest(hashes):
            raise ValueError("Invalid bundle file list")
        sealed = archive.read(KEY)
        source, count = re.subn(rb'(?m)^_SEAL = "[0-9a-f]{64}"$', b'_SEAL = ""', sealed)
        if count != 1 or inventory.seal(hashes, KEY.removeprefix(BUNDLE), source) != sealed:
            raise ValueError("Invalid bundle inventory seal")
        plist = plistlib.loads(archive.read(BASE + "Info.plist"))
        if plist["CFBundleExecutable"] != "ResetKitty" or plist["LSMinimumSystemVersion"] != ARCH[arch][1]:
            raise ValueError("Incorrect bundle metadata")
        if not any("/lib-dynload/_tkinter." in name for name in members):
            raise ValueError("Missing Tkinter")


def build(arch, shared, cc):
    files = dict(shared)
    versions = [assignment.value.value for assignment in ast.parse(files[APP + "app.py"]).body
                if isinstance(assignment, ast.Assign) and isinstance(assignment.targets[0], ast.Name)
                and assignment.targets[0].id == "VERSION" and isinstance(assignment.value, ast.Constant)]
    version = versions[0] if versions else "1.0.0"
    if not re.fullmatch(r"[0-9]+(?:[.][0-9]+){0,2}", version):
        raise ValueError("Invalid macOS version")
    files["Info.plist"] = plistlib.dumps(dict(
        CFBundleDisplayName="ResetKitty", CFBundleName="ResetKitty", CFBundleExecutable="ResetKitty",
        CFBundleIdentifier="app.resetkitty.desktop", CFBundlePackageType="APPL", CFBundleVersion=version,
        CFBundleShortVersionString=version, CFBundleInfoDictionaryVersion="6.0", CFBundleDevelopmentRegion="en",
        CFBundleIconFile="ResetKitty.icns", NSHighResolutionCapable=True,
        LSMinimumSystemVersion=ARCH[arch][1], LSUIElement=True))
    final = RELEASE / f"ResetKitty-macOS-{arch}.zip"
    with tempfile.TemporaryDirectory(dir=CACHE) as folder:
        work = Path(folder)
        runtime(files, arch, work, cc)
        path = work / final.name
        with ZipFile(path, "w") as archive:
            paths = {BASE + name: data for name, data in files.items()}
            relative = KEY.removeprefix(BUNDLE)
            hashes = {name.removeprefix(BUNDLE): hashlib.sha256(data).hexdigest()
                      for name, data in paths.items()}
            paths[KEY] = inventory.seal(hashes, relative, paths[KEY])
            hashes[relative] = hashlib.sha256(paths[KEY]).hexdigest()
            paths[LIST] = inventory.manifest(hashes)
            for name, data in sorted(paths.items()):
                entry = ZipInfo(name, date_time=(2026, 4, 14, 0, 0, 0))
                entry.create_system = 3
                mode = 0o755 if name.endswith((".dylib", ".so", "/ResetKitty")) else 0o644
                entry.external_attr = (stat.S_IFREG | mode) << 16
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        verify(path, arch)
        path.replace(final)
    print(final.name, final.stat().st_size, digest(final), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arch", choices=tuple(ARCH), nargs="?")
    parser.add_argument("--verify", action="store_true", help="Verify an existing release without downloading or compiling")
    args = parser.parse_args()
    targets = [args.arch] if args.arch else list(ARCH)
    if args.verify:
        for arch in targets:
            verify(RELEASE / f"ResetKitty-macOS-{arch}.zip", arch)
            print(arch, "OK")
    else:
        CACHE.mkdir(parents=True, exist_ok=True)
        RELEASE.mkdir(parents=True, exist_ok=True)
        shared = assets()
        shared.update(notices())
        cc = compiler()
        for arch in targets:
            build(arch, shared, cc)
