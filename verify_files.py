"""Verify the shipped files with the Python standard library, before installation."""

from hashlib import sha256
from pathlib import Path


def verify(root):
    rows = (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    bad = []
    for line in rows:
        checksum, rel = line.split("  ", 1)
        p = (root / rel).resolve()
        if (
            not p.is_relative_to(root)
            or not p.is_file()
            or sha256(p.read_bytes()).hexdigest() != checksum
        ):
            bad.append(rel)
    if bad or not rows:
        raise SystemExit("Missing or altered files: " + ", ".join(bad))
    print(f"PASS | {len(rows)} files verified")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
