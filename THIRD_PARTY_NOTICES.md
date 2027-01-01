# Third-party notices for ResetKitty Desktop 1.8.7

The [GPLv3](LICENSE) covers ResetKitty’s own desktop code and original app assets. Third-party components retain their respective licenses. Bundled notices are included in the Windows and Linux archives under `licenses` and in the macOS app resources. The packaging scripts preserve upstream notices when rebuilding.

## Application and runtime

- [Python](https://www.python.org/psf/license/) and [Tcl/Tk](https://www.tcl-lang.org/software/tcltk/license.html) provide the runtime and user interface. Windows and macOS runtime archives come from [Python Build Standalone](https://github.com/astral-sh/python-build-standalone). The build scripts record the versions, hashes and source locations.
- Windows and Linux use [PyInstaller](https://pyinstaller.org/en/stable/license.html) 6.22.3, including its bootloader exception. The Windows build also bundles the [certifi](https://github.com/certifi/python-certifi) CA certificate bundle, version 2026.11.20.
- The Microsoft Visual C++ runtime libraries vcruntime140.dll and vcruntime140_1.dll supplied with the Windows Python runtime are Microsoft components. Their [redistribution terms](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution) apply separately.
- Time zone data comes from the [IANA Time Zone Database](https://www.iana.org/time-zones). The generated region table and regeneration script are included in the source.

## Linux

The Linux build is based in part on the work of the FreeType Team (https://freetype.org/). See [the Linux builder](desktop/packaging/linux/build_onefile.py) for the list of bundled library notices.

The Linux application loads [GNU FriBidi](https://github.com/fribidi/fribidi) 1.0.13 from Ubuntu package libfribidi0 1.0.13-3build1. Its [copyright notice](third_party/fribidi/copyright), [LGPL](third_party/fribidi/COPYING) and [corresponding upstream and Debian sources](third_party/fribidi/) are included. The archives were obtained from the [Ubuntu package archive](https://archive.ubuntu.com/ubuntu/pool/main/f/fribidi/).

To modify the library, use a clean Ubuntu 24.04 build environment with the package build dependencies installed. Run the following commands in the third_party/fribidi directory.

```sh
dpkg-source -x fribidi_1.0.13-3build1.dsc
cd fribidi-1.0.13
# Apply your changes, then build the binary package.
dpkg-buildpackage -b -uc -us
```

Install your rebuilt libfribidi0 package in the isolated build environment. Run the [Linux build](desktop/README.md#linux-x64) again to collect the replacement library. You may also run the Python source directly with a compatible system library.
