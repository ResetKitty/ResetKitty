"""Build the single-file Linux x86-64 executable on Ubuntu 24.04.

From desktop/ run:
    /usr/bin/python3 -B packaging/linux/build_onefile.py --stage /path/to/staging

Requires uv, binutils, libpython3.12t64, libtk8.6 and libtcl8.6. No root
access is needed. Reuse verified Tk packages from STAGE/build/xft when
available. All build tools and caches stay under STAGE/build/linux-*.
"""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packaging"))
from fingerprint import build_id

NAME = "ResetKitty-Linux-x64"
ASSETS = ("sprites.json", "icon.png", "icon.ico", "README.md", "origin.txt")
TOOLS = ("pyinstaller==6.22.3", "pyinstaller-hooks-contrib==2026.11",
         "altgraph==0.17.5", "packaging==26.4", "setuptools==84.2.1")
# Matching Ubuntu Noble modules. The BLT dependency is linked into _tkinter.
TK = {
    "python3-tk": ("p/python3-stdlib-extensions/python3-tk_3.12.3-0ubuntu1_amd64.deb",
                   "33483780e4ee964a876d91fb9680f3f26da4167c7052eb28301b4abf6301c0dd"),
    "tk8.6-blt2.5": ("b/blt/tk8.6-blt2.5_2.5.3+dfsg-7build1_amd64.deb",
                     "dd015b5e0c59ed98f98333264bfcd4516149312030ba02b18c31a7940c887e5e"),
}
SYSTEM_LIBS = """
libpython3.12t64 libfribidi0 zlib1g libexpat1 libssl3t64 liblzma5 libbz2-1.0
libffi8 libxau6 libpng16-16t64 libfreetype6 libmd0 libbrotli1 libx11-6 libtk8.6
libtcl8.6 libxdmcp6 libxext6 libbsd0 libxss1 libxft2 libxrender1 libfontconfig1
""".split()


def environment(tools):
    for name in ("tmp", "home", "cache"):
        (tools / name).mkdir(exist_ok=True)
    env = dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", HOME=str(tools / "home"),
               TMPDIR=str(tools / "tmp"), UV_CACHE_DIR=str(tools / "cache"),
               PYINSTALLER_CONFIG_DIR=str(tools / "cache/pyinstaller"),
               PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    venv = tools / "venv"
    python = venv / "bin/python"
    marker = tools / "installed.txt"
    versions = "\n".join(TOOLS) + "\n"
    if not (python.is_file() and marker.is_file() and marker.read_text() == versions):
        uv = shutil.which("uv")
        if not uv:
            raise SystemExit("Install uv in the build environment first.")
        if not python.is_file():
            subprocess.run([uv, "venv", "--no-config", "--no-project", "--no-python-downloads",
                            "--python", "/usr/bin/python3.12", venv], env=env, check=True)
        subprocess.run([uv, "pip", "install", "--no-config", "--python", python,
                        "--default-index", "https://pypi.org/simple", "--only-binary", ":all:",
                        *TOOLS], env=env, check=True)
        marker.write_text(versions)
    return python, env


def prepare_tk(tools, env):
    xft = tools / "xft"
    for package, (relative, expected) in TK.items():
        filename = package + ".deb"
        archive = tools.parent / "xft" / filename
        if not archive.is_file():
            archive = tools / filename
            if not archive.exists():
                url = "https://archive.ubuntu.com/ubuntu/pool/main/" + relative
                with urllib.request.urlopen(url, timeout=45) as response:
                    payload = response.read()
                if hashlib.sha256(payload).hexdigest() != expected:
                    raise ValueError(f"Checksum mismatch for {package}")
                archive.write_bytes(payload)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Checksum mismatch for {archive}")
        subprocess.run(["dpkg-deb", "-x", archive, xft], env=env, check=True)
    lib = xft / "usr/lib"
    py = lib / "python3.12"
    env["PYTHONPATH"] = os.pathsep.join(map(str, [py, py / "lib-dynload"]))
    env["LD_LIBRARY_PATH"] = str(lib)


def notices(tools, target):
    target.mkdir(exist_ok=True)
    for package in SYSTEM_LIBS + list(TK):
        prefix = tools / "xft/usr" if package in TK else Path("/usr")
        shutil.copyfile(prefix / "share/doc" / package / "copyright", target / f"NOTICE.{package}")
    for license_name in "Apache-2.0 Artistic GPL-1 GPL-2 GPL-3 LGPL-2 LGPL-2.1 MPL-1.1".split():
        shutil.copyfile(Path("/usr/share/common-licenses") / license_name, target / license_name)
    packages = tools / "venv/lib/python3.12/site-packages"
    copying, = packages.glob("pyinstaller-*.dist-info/licenses/COPYING.txt")
    shutil.copyfile(copying, target / "COPYING.PyInstaller.txt")


def build(stage):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise SystemExit("Build this target on Linux x86-64.")
    work = stage / "build/linux-onefile"
    tools = stage / "build/linux-tools"
    release = stage / "release"
    for directory in (work, tools, release):
        directory.mkdir(parents=True, exist_ok=True)
    python, env = environment(tools)
    prepare_tk(tools, env)
    licenses = work / "licenses"
    notices(tools, licenses)
    identity = work / "ResetKitty.build"
    identity.write_bytes(build_id(ROOT))
    args = [python, "-B", "-s", "-m", "PyInstaller", "--onefile", "--windowed", "--noupx",
            "--noconfirm", "--clean", "--name", NAME, "--paths", ROOT,
            "--specpath", work, "--workpath", work / "analysis", "--distpath", work / "dist",
            "--add-data", f"{identity}:.", "--add-data", f"{licenses}:licenses"]
    for name in ASSETS:
        args.extend(["--add-data", f"{ROOT / 'resetkitty' / name}:resetkitty"])
    subprocess.run([*args, ROOT / "packaging/single.py"], cwd=work, env=env, check=True)
    binary = work / "dist" / NAME
    if build_id(ROOT) != identity.read_bytes():
        raise RuntimeError("Application sources changed during the build. Please rebuild.")
    # Check the actual archive before replacing an existing release.
    subprocess.run([python, "-I", "-B", "-c", """
from pathlib import Path
import sys
from PyInstaller.archive.readers import CArchiveReader
archive = CArchiveReader(sys.argv[1])
if archive.extract('ResetKitty.build') != Path(sys.argv[2]).read_bytes():
    raise ValueError('Unexpected build fingerprint')
for asset in sys.argv[4:]:
    if archive.extract('resetkitty/' + asset) != (Path(sys.argv[3]) / asset).read_bytes():
        raise ValueError('Asset mismatch: ' + asset)
for name in ('libXft.so.2', 'libtk8.6.so', 'libtcl8.6.so', 'licenses/COPYING.PyInstaller.txt'):
    if name not in archive.toc:
        raise ValueError('Not bundled: ' + name)
""", binary, identity, ROOT / "resetkitty", *ASSETS], cwd=work, env=env, check=True)
    dest = release / NAME
    binary.chmod(0o755)
    binary.replace(dest)
    print(f"{hashlib.sha256(dest.read_bytes()).hexdigest()}  {dest}  ({dest.stat().st_size} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, type=Path, help="Build and release directory")
    build(parser.parse_args().stage.expanduser().resolve())
