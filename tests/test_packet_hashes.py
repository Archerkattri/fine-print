"""Guard the sha256 table in the external-review packet.

The packet tells a reviewer to hash each artifact and compare. That only works
if the recorded digests match the files as stored, which is why the artifacts
are normalized to LF in `.gitattributes`. This test fails if a pinned file
changes without the table being updated, or if line endings drift again.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKET = ROOT / "selection" / "EXTERNAL-REVIEW-PACKET.md"

ROW = re.compile(r"^\| `(selection/[^`]+)` \| `([0-9a-f]{64})` \|", re.M)


def _rows() -> list[tuple[str, str]]:
    return ROW.findall(PACKET.read_text(encoding="utf-8"))


def test_packet_lists_artifacts():
    assert len(_rows()) >= 15


def test_every_pinned_artifact_hashes_to_its_recorded_value():
    mismatched = []
    for name, expected in _rows():
        path = ROOT / name
        assert path.is_file(), f"packet pins a missing file: {name}"
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            mismatched.append((name, expected, actual))
    assert not mismatched, f"packet digests are stale: {mismatched}"


def test_hashed_artifacts_have_no_carriage_returns():
    """CRLF would make the digests platform-dependent."""
    offenders = [
        name for name, _ in _rows() if b"\r\n" in (ROOT / name).read_bytes()]
    assert not offenders, f"hashed artifacts contain CRLF: {offenders}"
