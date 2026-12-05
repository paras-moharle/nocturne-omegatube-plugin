#!/usr/bin/env python3
"""Write a deterministic SDK root archive and the corresponding SHA-256 file."""
import argparse
import hashlib
import os
import stat
import tempfile
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from validate_plugin import ROOT, Invalid, read_tree, read_zip, validate


def package(root, output):
    files = read_tree(root)
    validate(files)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / output.name
        with ZipFile(staging, "w", ZIP_STORED) as z:
            # PNGs are already compressed. STORE makes archive bytes independent
            # of the system's zlib implementation and leaves 99% of the SDK budget.
            for name in sorted(files):
                entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                z.writestr(entry, files[name])
        validate(read_zip(staging))
        digest = hashlib.sha256(staging.read_bytes()).hexdigest()
        checksum = output.with_name(output.name + ".sha256")
        staged_checksum = Path(temp) / checksum.name
        staged_checksum.write_text(f"{digest}  {output.name}\n", encoding="ascii")
        os.replace(staging, output)
        os.replace(staged_checksum, checksum)
    return digest


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--output", type=Path, default=ROOT / "plugin.zip")
    args = cli.parse_args()
    try:
        digest = package(args.root, args.output)
    except (OSError, Invalid) as exc:
        cli.exit(1, f"FAIL: {exc}\n")
    print(f"{args.output.name} · {args.output.stat().st_size:,} bytes · SHA-256 {digest}")


if __name__ == "__main__":
    main()
