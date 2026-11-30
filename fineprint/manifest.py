"""Run manifests: bind every result to code, environment, data and command.

G1 requires that a new result row resolves to code SHA, dependency versions,
data hashes, seeds, command and outputs. This module is dependency-free so it
can run before the calibration stack is installed.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1

PACKAGES = (
    "fine-print",
    "mapie",
    "scikit-learn",
    "numpy",
    "scipy",
    "joblib",
    "pandas",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def created_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _git(root: Path, *args: str) -> str | None:
    try:
        return subprocess.check_output(
            ["git", *args], cwd=root, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def code_state(root: Path | str = PROJECT_ROOT) -> dict:
    """Git identity plus a digest of the Python sources that produced a run."""
    root = Path(root)
    digest = hashlib.sha256()
    sources = sorted((root / "fineprint").glob("*.py"))
    for path in sources:
        digest.update(path.name.encode("utf-8") + b"\0" + path.read_bytes() + b"\0")
    status = _git(root, "status", "--porcelain=v1", "--", "fineprint", "scripts")
    revision = _git(root, "rev-parse", "HEAD")
    return {
        "revision": revision,
        "dirty": None if status is None else bool(status.strip()),
        "source_sha256": digest.hexdigest(),
        "n_source_files": len(sources),
    }


def package_versions(distributions=PACKAGES) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for name in distributions:
        try:
            out[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out[name] = None
    return out


def sha256_json(payload) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def display_path(path: str | Path, root: Path | str = PROJECT_ROOT) -> str:
    """Render an output path for a manifest without leaking an absolute home path.

    Paths inside the repository become POSIX-style paths relative to its root;
    anything outside is left absolute, because it genuinely is not in the repo.
    """
    path = Path(path).resolve()
    root = Path(root).resolve()
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def build_manifest(
    *,
    command: str | list[str],
    datasets: dict | None = None,
    seeds: dict | None = None,
    outputs: dict | None = None,
    extra: dict | None = None,
    root: Path | str = PROJECT_ROOT,
) -> dict:
    if isinstance(command, list):
        command = " ".join(command)
    return {
        "schema_version": SCHEMA_VERSION,
        "created_utc": created_utc(),
        "command": command,
        "argv": list(sys.argv),
        "python": sys.version.split()[0],
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
        },
        "code": code_state(root),
        "packages": package_versions(),
        "datasets": datasets or {},
        "seeds": seeds or {},
        "outputs": outputs or {},
        "extra": extra or {},
    }


def write_manifest(path: str | Path, manifest: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    # LF on every platform so the committed bytes are hashable identically.
    tmp.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    tmp.replace(path)
    return path


def verify_manifest(path: str | Path) -> dict:
    """Load a manifest and assert the shape downstream code relies on."""
    data = json.loads(Path(path).read_text())
    required = (
        "schema_version",
        "created_utc",
        "command",
        "code",
        "packages",
        "datasets",
        "seeds",
        "outputs",
    )
    missing = [key for key in required if key not in data]
    if missing:
        raise ValueError(f"manifest missing keys: {missing}")
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(
            f"unsupported manifest schema {data['schema_version']}, "
            f"expected {SCHEMA_VERSION}"
        )
    return data
