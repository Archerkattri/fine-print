"""Run-manifest contract: every result resolves to code/data/command."""

import json

import pytest

from fineprint.manifest import (
    SCHEMA_VERSION,
    build_manifest,
    sha256_json,
    verify_manifest,
    write_manifest,
)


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
