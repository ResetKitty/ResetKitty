"""Match a single-file build to its source snapshot. This is not a signature."""
import hashlib
from pathlib import Path


def build_id(root: Path) -> bytes:
    app = root / "resetkitty"
    paths = [*app.glob("*.py"), root / "packaging/single.py"]
    paths += [app / name for name in ("origin.txt", "sprites.json", "icon.ico", "icon.png", "README.md")]
    return "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n"
        for path in sorted(paths)
    ).encode("ascii")
