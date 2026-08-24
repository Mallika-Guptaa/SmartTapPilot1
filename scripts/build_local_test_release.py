from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from scripts.build_release import PROJECT_ROOT, _git_state, _release_files


DEFAULT_OUTPUT = PROJECT_ROOT / "dist" / "smarttap-local-test.zip"


def build_local_test_release(
    output_path: Path = DEFAULT_OUTPUT,
    *,
    project_root: Path = PROJECT_ROOT,
) -> dict[str, object]:
    project_root = project_root.resolve()
    output_path = output_path.resolve()

    required_files = [
        project_root / "requirements-prod.txt",
        project_root / "START-SMARTTAP-LOCAL.bat",
        project_root / "deploy" / "setup-local-test.ps1",
        project_root / "deploy" / "start-local-test.ps1",
        project_root / "deploy" / "LOCAL-TEST-INSTRUCTIONS.md",
        project_root / "web" / "dist" / "index.html",
    ]
    missing = [
        str(path.relative_to(project_root))
        for path in required_files
        if not path.is_file()
    ]
    if missing:
        raise FileNotFoundError(
            "Local-test release prerequisites are missing: " + ", ".join(missing)
        )

    built_index = (project_root / "web" / "dist" / "index.html").read_text(
        encoding="utf-8"
    )
    if "/smarttap/pilot1/" in built_index:
        raise ValueError(
            "The React build still targets /smarttap/pilot1/. "
            "Build it with VITE_PUBLIC_BASE_PATH=/ before creating the local ZIP."
        )
    if "/assets/" not in built_index:
        raise ValueError("The React build does not contain localhost root asset paths.")

    files = _release_files(project_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    git_revision, git_dirty = _git_state(project_root)

    file_hashes: dict[str, str] = {}
    with zipfile.ZipFile(
        output_path,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as archive:
        for path in files:
            relative = path.relative_to(project_root).as_posix()
            archive.write(path, relative)
            file_hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()

        manifest = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "git_revision": git_revision,
            "git_dirty": git_dirty,
            "release_kind": "localhost-test",
            "public_url": "http://127.0.0.1:8000/",
            "public_path": "/",
            "openet_required": False,
            "file_count": len(files),
            "files": file_hashes,
            "excluded_runtime_data": ["data/openet", "data/agrimet"],
        }
        archive.writestr(
            "release-manifest.json",
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        )

    archive_sha256 = hashlib.sha256(output_path.read_bytes()).hexdigest()
    checksum_path = output_path.with_suffix(output_path.suffix + ".sha256")
    checksum_path.write_text(
        f"{archive_sha256}  {output_path.name}\n",
        encoding="utf-8",
    )

    return {
        "output": str(output_path),
        "checksum_file": str(checksum_path),
        "sha256": archive_sha256,
        "file_count": len(files),
        "size_bytes": output_path.stat().st_size,
        "git_revision": git_revision,
        "git_dirty": git_dirty,
        "public_url": "http://127.0.0.1:8000/",
        "openet_required": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the SmartTap localhost testing ZIP without runtime datasets."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"ZIP destination (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    try:
        report = build_local_test_release(args.output)
    except (FileNotFoundError, OSError, ValueError, zipfile.BadZipFile) as exc:
        print(json.dumps({"status": "error", "detail": str(exc)}, indent=2))
        return 1

    print(json.dumps({"status": "ok", **report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
