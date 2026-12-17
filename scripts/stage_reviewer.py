"""Stage only the inspected compiled Research tree. Never publish or update pins."""
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "apps/anisometric/dist-research"
DOCS = ROOT / "docs/release"


def inputs():
    files = {"README.md": DOCS / "reviewer.md.in", "preview.webp": ROOT / "docs/assets/evidence.webp"}
    for source in SITE.rglob("*"):
        if source.is_symlink():
            raise ValueError("Unexpected link in build")
        if not source.is_dir():
            files["site/" + source.relative_to(SITE).as_posix()] = source
    return files


def stage(destination):
    if destination.resolve().is_relative_to(ROOT):
        raise ValueError("Choose a fresh directory outside the checkout")
    data = {}
    for name, path in sorted(inputs().items()):
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(ROOT):
            raise ValueError(name)
        data[name] = path.read_bytes()
    manifest = "".join(f"{hashlib.sha256(b).hexdigest()}  {k}\n" for k, b in data.items()).encode()
    if manifest != (DOCS / "reviewer.sha256").read_bytes():
        raise ValueError("Export differs from inspected bytes. Review differences before repinning.")
    destination.mkdir(mode=0o700, exist_ok=False)
    for name, content in data.items():
        p = destination / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(content)
    (destination / "SHA256SUMS").write_bytes(manifest)
    print("SHA256SUMS digest", hashlib.sha256(manifest).hexdigest())


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
