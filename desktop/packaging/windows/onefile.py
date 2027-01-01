"""Build one x64 Windows GUI executable on Linux with Wine and PyInstaller.

python3 -B packaging/windows/onefile.py --stage /path/to/staging --wine-root /path/to/extracted-wine

Requires Python 3.12+, curl, zstd, xvfb-run, and Debian's x64 Wine installation
tree (usr/lib/wine/wine64). The existing portable ZIP builder remains separate.
A populated build/win-pyinstaller/cache permits offline rebuilds.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]
from build import FILES as RUNTIMES, digest
from fingerprint import build_id

NAME = "ResetKitty-Windows-x64"
ASSETS = ("sprites.json", "icon.png", "icon.ico", "README.md", "origin.txt")
# Published PyPI wheel digests. pip installs only these files, without an index.
WHEELS = {
    "altgraph-0.17.5-py2.py3-none-any.whl": "f3a22400bce1b0c701683820ac4f3b159cd301acab067c51c653e06961600597",
    "certifi-2026.11.20-py3-none-any.whl": "7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f",
    "packaging-26.4-py3-none-any.whl": "81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2",
    "pefile-2024.8.26-py3-none-any.whl": "76f8b485dcd3b1bb8166f1128d395fa3d87af26360c2358fb75b80019b957c6f",
    "pyinstaller_hooks_contrib-2026.11-py3-none-any.whl": "20709535dc4e30d19b1767097ce622f40e12c3112b88d084a1289d01f1183f1b",
    "pyinstaller-6.22.3-py3-none-win_amd64.whl": "500bd58c7bf7e584a8435adccbd763a0b918d5c12b08d74ff50fd79b2915458b",
    "pywin32_ctypes-0.2.3-py3-none-any.whl": "8a1513379d709975552d202d942d9837758905c8d01eb82b8bcc30918929e7b8",
    "setuptools-84.2.1-py3-none-any.whl": "ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2",
}


def fetch(cache):
    def download(url):
        return subprocess.check_output(["curl", "-q", "--proto", "=https", "-fsSL",
                                        "--retry", "2", "--max-time", "300", url])
    for name in ["runtime.tar.gz", "full.tar.zst", *WHEELS]:
        path = cache / name
        expected = WHEELS[name] if name in WHEELS else RUNTIMES[name][1]
        if path.is_file() and digest(path) == expected:
            continue
        if name in WHEELS:
            package, version, _ = name.split("-", 2)
            info = json.loads(download(f"https://pypi.org/pypi/{package}/{version}/json"))
            url = next(f["url"] for f in info["urls"] if f["filename"] == name)
        else:
            url = RUNTIMES[name][0]
        data = download(url)
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Unexpected SHA-256 for " + name)
        path.write_bytes(data)


def toolchain(work, wine_root):
    cache = work / "cache"
    lib = wine_root / "usr/lib"
    drive = work / "prefix/drive_c"
    env = dict(PATH="/usr/bin:/bin", HOME=str(work / "home"), LC_ALL="C.UTF-8",
               TMPDIR=str(work / "tmp"), XDG_RUNTIME_DIR=str(work / "run"),
               WINEARCH="win64", WINEPREFIX=str(work / "prefix"), WINEDLLOVERRIDES="mscoree,mshtml=",
               WINELOADER=str(lib / "wine/wine64"), WINESERVER=str(lib / "wine/wineserver64"),
               WINEDLLPATH=str(lib / "x86_64-linux-gnu/wine"), WINEDEBUG="-all,err+all",
               DBUS_SESSION_BUS_ADDRESS="disabled:", DBUS_SYSTEM_BUS_ADDRESS="disabled:")

    def run(*args, check=True):
        cmd = ["xvfb-run", "-a", "-n", "755", "-s", "-screen 0 1280x900x24 -nolisten tcp",
               env["WINELOADER"], *args]
        # Explicit pipes also give Wine Python valid standard handles in a CI job.
        result = subprocess.run(cmd, cwd=work, env=env, timeout=240, input=b"",
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if check:
            print(result.stdout.decode("utf8", errors="replace").strip(), flush=True)
            result.check_returncode()

    if not (drive / "windows/system32/kernel32.dll").exists():
        run("wineboot", "-i", check=False)
    zlib = wine_root / "usr/x86_64-w64-mingw32/lib/zlib1.dll"
    target = drive / "windows/system32/zlib1.dll"
    if not target.exists() and zlib.is_file():
        shutil.copyfile(zlib, target)
    if not (drive / "python/python.exe").is_file():
        with tarfile.open(cache / "runtime.tar.gz") as archive:
            archive.extractall(drive, filter="data")
    python = r"C:\python\python.exe"
    run(python, "-IB", "-m", "pip", "install", "--no-index", "--disable-pip-version-check",
        "--no-cache-dir", "--no-compile", "--no-deps", "--no-warn-script-location",
        *["cache\\" + name for name in WHEELS])
    return run, drive, python


def assets(folder, work):
    cache = work / "cache"
    (folder / "ResetKitty.build").write_bytes(build_id(ROOT))
    shutil.copyfile(ROOT / "packaging/single.py", folder / "single.py")
    app = folder / "resetkitty"
    app.mkdir()
    for path in [*(ROOT / "resetkitty").glob("*.py"), *(ROOT / "resetkitty" / n for n in ASSETS)]:
        if path.is_symlink():
            raise ValueError(f"Refusing a symbolic link: {path}")
        shutil.copyfile(path, app / path.name)
    licenses = folder / "licenses"
    licenses.mkdir()
    shutil.copyfile(folder.parent / "python/LICENSE.txt", licenses / "LICENSE.txt")
    with subprocess.Popen(["zstd", "-dcq", cache / "full.tar.zst"], stdout=subprocess.PIPE) as proc:
        with proc.stdout, tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            for member in archive:
                if member.isfile() and member.name.startswith("python/licenses/"):
                    (licenses / Path(member.name).name).write_bytes(archive.extractfile(member).read())
        if proc.wait():
            raise ValueError("Cannot read CPython runtime notices")
    for key, filename in (("pyinstaller-", "COPYING.txt"), ("certifi-", "LICENSE")):
        wheel = next(name for name in WHEELS if name.startswith(key))
        with zipfile.ZipFile(cache / wheel) as z:
            notice = next(n for n in z.namelist() if n.endswith("/licenses/" + filename))
            (licenses / (key[:-1] + ".txt")).write_bytes(z.read(notice))
            if key == "certifi-":
                (folder / "cacert.pem").write_bytes(z.read("certifi/cacert.pem"))
    version = re.search(r"^VERSION='(\d+\.\d+\.\d+)'", (app / "app.py").read_text("utf8"), re.M)[1]
    parts = (*map(int, version.split(".")), 0)
    (folder / "version.txt").write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={parts}, prodvers={parts}, mask=63, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904B0',[
    StringStruct('FileDescription','ResetKitty'), StringStruct('FileVersion','{version}'),
    StringStruct('ProductName','ResetKitty'), StringStruct('ProductVersion','{version}'),
    StringStruct('OriginalFilename','{NAME}.exe')])]),
    VarFileInfo([VarStruct('Translation',[1033,1200])])])""", encoding="ascii")


def verify(exe, cache):
    sys.path.insert(0, str(cache / next(n for n in WHEELS if n.startswith("pyinstaller-"))))
    from PyInstaller.archive.readers import CArchiveReader
    image = exe.read_bytes()
    pe = struct.unpack_from("<I", image, 60)[0]
    if image[pe:pe+6] != b"PE\0\0\x64\x86" or struct.unpack_from("<H", image, pe+24+68)[0] != 2:
        raise ValueError("Expected Windows x64 GUI PE")
    archive = CArchiveReader(str(exe))
    required = {"python313.dll", "_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "VCRUNTIME140.dll",
                r"_tcl_data\init.tcl", r"_tk_data\tk.tcl", "_ssl.pyd", "libssl-3-x64.dll",
                "cacert.pem", r"licenses\LICENSE.txt", r"licenses\LICENSE.openssl-3.txt",
                r"licenses\LICENSE.tcl.txt", r"licenses\pyinstaller.txt", r"licenses\certifi.txt"}
    if missing := required.difference(archive.toc):
        raise ValueError(f"Missing runtime items: {missing}")
    modules = archive.open_embedded_archive("PYZ.pyz").toc
    for module in ("app", "strings", "pet", "popup", "tray_native", "recycle", "startup", "limits", "monitor"):
        if "resetkitty." + module not in modules:
            raise ValueError("Missing module " + module)
    if archive.extract("ResetKitty.build") != build_id(ROOT):
        raise ValueError("Source changed during packaging")
    for asset in ASSETS:
        if archive.extract("resetkitty\\" + asset) != (ROOT / "resetkitty" / asset).read_bytes():
            raise ValueError("Resource mismatch: " + asset)
    print(f"Verified {len(archive.toc)} bundle entries and {len(modules)} Python modules")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--wine-root", type=Path, required=True)
    args = parser.parse_args()
    stage = args.stage.resolve()
    work = stage / "build/win-pyinstaller"
    for name in ("home", "cache", "tmp", "run"):
        (work / name).mkdir(parents=True, exist_ok=True)
    fetch(work / "cache")
    run, drive, python = toolchain(work, args.wine_root.resolve())
    out = stage / "release" / (NAME + ".exe")
    out.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=drive, prefix="rk-") as tmp:
        folder = Path(tmp)
        assets(folder, work)
        entry = f"import os; os.chdir(r'C:\\{folder.name}'); import PyInstaller.__main__ as cli; cli.run()"
        data = ["cacert.pem:.", "ResetKitty.build:.", "licenses:licenses",
                *["resetkitty/" + name + ":resetkitty" for name in ASSETS]]
        run(python, "-IB", "-c", entry, "--onefile", "--windowed", "--noupx", "--clean",
            "--noconfirm", "--name", NAME, "--icon", "resetkitty/icon.ico", "--version-file", "version.txt",
            *(arg for item in data for arg in ("--add-data", item)), "single.py")
        exe = folder / "dist" / out.name
        verify(exe, work / "cache")
        exe.replace(out)
    print(f"{out}  {out.stat().st_size:,} bytes  SHA-256 {digest(out)}")


if __name__ == "__main__":
    main()
