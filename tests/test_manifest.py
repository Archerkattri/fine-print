"""Run-manifest contract: every result resolves to code/data/command."""

import json
from pathlib import Path

import pytest

from fineprint.manifest import (
    PROJECT_ROOT,
    SCHEMA_VERSION,
    build_manifest,
    display_path,
    sha256_json,
    verify_manifest,
    write_manifest,
)

SELECTION = PROJECT_ROOT / "selection"


def test_manifest_round_trip(tmp_path):
    manifest = build_manifest(
        command="python scripts/run_prospective_calibration.py --dataset diabetes",
        datasets={"diabetes": {"arrays_sha256": sha256_json([1, 2, 3])}},
        seeds={"split": 7},
        outputs={"coverage": 0.933},
    )
    path = write_manifest(tmp_path / "run.json", manifest)
    loaded = verify_manifest(path)

    assert loaded["schema_version"] == SCHEMA_VERSION
    assert loaded["seeds"] == {"split": 7}
    assert loaded["outputs"]["coverage"] == 0.933
    assert len(loaded["code"]["source_sha256"]) == 64
    revision = loaded["code"]["revision"]
    assert revision is None or (len(revision) == 40 and revision.isalnum())


def test_manifest_requires_core_keys(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text(json.dumps({"schema_version": SCHEMA_VERSION}))
    with pytest.raises(ValueError, match="missing keys"):
        verify_manifest(path)


def test_manifest_rejects_unknown_schema(tmp_path):
    manifest = build_manifest(command="x")
    manifest["schema_version"] = 999
    path = write_manifest(tmp_path / "future.json", manifest)
    with pytest.raises(ValueError, match="unsupported manifest schema"):
        verify_manifest(path)


def test_manifest_is_deterministic_apart_from_timestamp():
    a = build_manifest(command="same", seeds={"s": 1})
    b = build_manifest(command="same", seeds={"s": 1})
    assert a["code"] == b["code"]
    assert a["packages"] == b["packages"]
    assert a["command"] == b["command"]


def test_display_path_is_repo_relative_inside_and_absolute_outside(tmp_path):
    assert display_path(SELECTION / "repetitions.json") == "selection/repetitions.json"
    outside = tmp_path / "elsewhere.json"
    assert display_path(outside) == str(outside.resolve())


def test_committed_manifests_do_not_leak_absolute_paths():
    """A manifest is a committed artifact, so it must not carry a home path."""
    manifests = sorted(SELECTION.glob("*-manifest.json"))
    assert manifests, "no committed manifests found"
    for path in manifests:
        outputs = json.loads(path.read_text(encoding="utf-8"))["outputs"]
        for key, value in outputs.items():
            if isinstance(value, str):
                assert not Path(value).is_absolute(), f"{path.name}: {key}={value}"
                assert ":" not in value, f"{path.name}: {key}={value}"
