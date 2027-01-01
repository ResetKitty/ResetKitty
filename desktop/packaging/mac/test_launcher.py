"""Exercise native path handling and embedded Python on Linux with a synthetic app."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1] / "build/mac"


@unittest.skipUnless(sys.platform == "linux", "This test supplies the Linux dyld shim")
class LauncherTest(unittest.TestCase):
    def test_bundle_paths_arguments_and_isolation(self):
        CACHE.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as temp:
            work = Path(temp).resolve()
            contents = work / "桌面猫 kitty/ResetKitty.app/Contents"
            app = contents / "Resources/resetkitty/app.py"
            exe = contents / "MacOS/ResetKitty"
            app.parent.mkdir(parents=True)
            exe.parent.mkdir()
            (contents / "Frameworks").mkdir()
            (contents / "Frameworks/python").symlink_to(sys.base_prefix)
            (work / "mach-o").mkdir()
            (work / "sys").mkdir()
            (work / "sys/syslimits.h").write_text("#include <limits.h>\n")
            (work / "mach-o/dyld.h").write_text("""
#include <unistd.h>
static int _NSGetExecutablePath(char *path, uint32_t *size) {
    ssize_t n = readlink("/proc/self/exe", path, *size - 1);
    if (n < 0) return -1;
    path[n] = 0;
    return 0;
}
""")
            app.write_text("""
import sys, os, json
env = {key: os.environ.get(key) for key in ('RESETKITTY_HOME', 'RESETKITTY_LAUNCHER',
                                      'TCL_LIBRARY', 'TK_LIBRARY', 'SSL_CERT_FILE')}
print(json.dumps([sys.argv, sys.executable, env, sys.flags.isolated, sys.flags.dont_write_bytecode]))
""")
            flags = subprocess.check_output(["python3-config", "--embed", "--includes", "--ldflags"], text=True)
            subprocess.run(["cc", "-I", work, HERE / "launcher.c", "-o", exe] + shlex.split(flags),
                           check=True, cwd=work, env=dict(os.environ, TMPDIR=str(work)))
            alias = work / "launcher"
            alias.symlink_to(exe)
            result = subprocess.check_output([alias, "--startup"], text=True, cwd=work,
                env=dict(HOME=str(work), TMPDIR=str(work), LD_LIBRARY_PATH=str(Path(sys.base_prefix) / "lib"),
                         RESETKITTY_HOME="/old/portable", RESETKITTY_LAUNCHER="/old/launcher",
                         PYTHONHOME="/invalid", PYTHONPATH="/invalid", LANG="C.UTF-8"))
            args, executable, env, isolated, nobytecode = json.loads(result)
            self.assertEqual(args, [str(app), "--startup"])
            self.assertIsNone(env["RESETKITTY_HOME"])
            self.assertEqual(executable, str(exe))
            self.assertEqual(env["RESETKITTY_LAUNCHER"], str(exe))
            for var, path in (("TCL_LIBRARY", "Frameworks/python/lib/tcl9.0"),
                              ("TK_LIBRARY", "Frameworks/python/lib/tk9.0"),
                              ("SSL_CERT_FILE", "Resources/cacert.pem")):
                self.assertEqual(env[var], str(contents / path))
            self.assertEqual((isolated, nobytecode), (1, 1))


if __name__ == "__main__":
    unittest.main()
