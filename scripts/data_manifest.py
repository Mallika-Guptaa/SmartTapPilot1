#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path


BUFFER_SIZE = 1024 * 1024


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(BUFFER_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def create_manifest(data_dir: Path, manifest_path: Path) -> int:
    files = sorted(path for path in data_dir.rglob("*") if path.is_file())
    if not files:
        print(f"No files were found under {data_dir}.", file=sys.stderr)
        return 1

    lines = [
        f"{file_sha256(path)}  {path.relative_to(data_dir).as_posix()}"
        for path in files
    ]
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(lines)} checksums to {manifest_path}.")
    return 0


def verify_manifest(data_dir: Path, manifest_path: Path) -> int:
    if not manifest_path.is_file():
        print(f"Manifest not found: {manifest_path}", file=sys.stderr)
        return 1

    failures: list[str] = []
    entries = 0
    for raw_line in manifest_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        entries += 1
        expected_hash, relative_path = line.split("  ", 1)
        target = data_dir / Path(relative_path)
        if not target.is_file():
            failures.append(f"missing: {relative_path}")
            continue
        actual_hash = file_sha256(target)
        if actual_hash != expected_hash:
            failures.append(f"checksum mismatch: {relative_path}")

    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"Verified {entries} files from {manifest_path}.")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create or verify a SmartTap data SHA-256 manifest.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("create", "verify"):
        subparser = subparsers.add_parser(command)
        subparser.add_argument("--data-dir", type=Path, required=True)
        subparser.add_argument("--manifest", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.command == "create":
        return create_manifest(args.data_dir, args.manifest)
    return verify_manifest(args.data_dir, args.manifest)


if __name__ == "__main__":
    sys.exit(main())

