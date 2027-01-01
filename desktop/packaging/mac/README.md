# ResetKitty macOS packaging

From the project root on Linux x86-64, run the following commands with Python 3.10+, curl, GNU tar and zstd. The optional launcher test also uses a C compiler and the matching Python development headers.

```sh
python3 -B packaging/mac/build.py
python3 -B packaging/mac/build.py --verify
python3 -B packaging/mac/test_launcher.py
```

The build and verification commands also accept a single architecture, `arm64` or `x64`. Build again after changing any application code, artwork, tracker address or documentation. The checks validate the archive structure and binary dependencies. Functional UI testing still requires a Mac.

The build retrieves pinned archives into `build/mac`, verifies their SHA-256 digests and caches them for offline rebuilds. The CPython 3.12.13 distributions and notices come from [Astral's 20260414 release](https://github.com/astral-sh/python-build-standalone/releases/tag/20260414). The compiler is [Zig 0.13.0](https://pypi.org/project/ziglang/0.13.0/). Each package contains its native launcher, CPython, Tk 9, Tcl 9, the bundled CA certificates and license files. The launcher follows the [runtime guidance for Tcl](https://gregoryszorc.com/docs/python-build-standalone/stable/quirks.html) and supplies the package's Tcl and Tk library paths before initializing Python.

Each `release/ResetKitty-macOS-{arm64,x64}.zip` contains only `ResetKitty.app`. Move it to Applications before enabling login startup. The runtime targets macOS 11 or later for Apple Silicon and macOS 10.15 or later for Intel. The launcher sets `RESETKITTY_LAUNCHER` to the resolved path of `Contents/MacOS/ResetKitty`, clears any inherited `RESETKITTY_HOME` and forwards command-line arguments including `--startup`. User settings live in `~/Library/Application Support/ResetKitty`.

The bundle includes `Contents/Resources/resetkitty/README.md`. The file list at `Contents/Resources/ResetKitty.files` covers all other files using paths relative to `ResetKitty.app`. Verification also checks the inventory seal in `Contents/Resources/resetkitty/inventory.py`.

These builds have no Developer ID signature or Apple notarization. macOS can block downloaded software. Before distributing to other users, sign and notarize on macOS and verify normal launch, background startup, window interaction, and removal on both architectures.
