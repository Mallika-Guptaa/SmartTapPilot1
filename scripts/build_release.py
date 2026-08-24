from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = PROJECT_ROOT / "dist" / "smarttap-release.zip"
PUBLIC_PATH = "/smarttap/pilot1/"

EXCLUDED_PARTS = {
    ".git",
    ".cache",
    ".pytest_cache",
    ".venv",
    ".venv-local",
    "__pycache__",
    "node_modules",
    "outputs",
    "venv",
}
EXCLUDED_ROOTS = {"artifacts", "dist"}
EXCLUDED_DATA_DIRS = {
    Path("data") / "agrimet",
    Path("data") / "source" / "openet",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tsbuildinfo"}


def _is_included(relative_path: Path) -> bool:
    if relative_path.parts[0] in EXCLUDED_ROOTS:
        return False
    if any(part in EXCLUDED_PARTS for part in relative_path.parts):
        return False
    if relative_path.suffix in EXCLUDED_SUFFIXES:
        return False
    return not any(
        relative_path == excluded or excluded in relative_path.parents
        for excluded in EXCLUDED_DATA_DIRS
    )


def _release_files(project_root: Path) -> list[Path]:
    return sorted(
        path
        for path in project_root.rglob("*")
        if path.is_file()
        and not path.is_symlink()
        and _is_included(path.relative_to(project_root))
    )


def _git_state(project_root: Path) -> tuple[str | None, bool | None]:
    revision_result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=project_root,
        capture_output=True,
        check=False,
        text=True,
    )
    revision = revision_result.stdout.strip()
    if revision_result.returncode != 0 or not revision:
        return None, None

    status_result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=project_root,
        capture_output=True,
        check=False,
        text=True,
    )
    dirty = bool(status_result.stdout.strip()) if status_result.returncode == 0 else None
    return revision, dirty


def build_release(
    output_path: Path = DEFAULT_OUTPUT,
    *,
    project_root: Path = PROJECT_ROOT,
) -> dict[str, object]:
    project_root = project_root.resolve()
    output_path = output_path.resolve()

    required_files = [
        project_root / "requirements-prod.txt",
        project_root / "deploy" / "start-api.ps1",
        project_root / "deploy" / "start-smarttap.bat",
        project_root / "deploy" / "SERVER-INSTALL-STEPS.md",
        project_root / "web" / "dist" / "index.html",
    ]
    missing = [str(path.relative_to(project_root)) for path in required_files if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "Release prerequisites are missing: " + ", ".join(missing)
        )

    built_index = (project_root / "web" / "dist" / "index.html").read_text(
        encoding="utf-8"
    )
    if PUBLIC_PATH not in built_index:
        raise ValueError(
            f"The React build is not configured for the required public path {PUBLIC_PATH}"
        )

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
            "public_path": PUBLIC_PATH,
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
        "public_path": PUBLIC_PATH,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a server-transfer ZIP without runtime data or local caches."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"ZIP destination (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    try:
        report = build_release(args.output)
    except (FileNotFoundError, OSError, ValueError, zipfile.BadZipFile) as exc:
        print(json.dumps({"status": "error", "detail": str(exc)}, indent=2))
        return 1

    print(json.dumps({"status": "ok", **report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
