"""Optional ONE OpenML selection set (V4 D3, time-boxed): house_16H.

Regression, 22,784 x 16, no NaNs, licence Public. Rejected alternative:
OpenML 'california' (43979) is the tabular-benchmark CLASSIFICATION
transform (binarized target) — unsuitable for the regression protocol.
Recorded per D3: data_id + version + OpenML MD5 + sha256 of downloaded
bytes + license + fetch time. Loader pins shape + published MD5.
"""
from __future__ import annotations

import gzip
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.datasets import fetch_openml, get_data_home

NAME = "house_16H"
DATA_ID = 574
VERSION = 1
OPENML_MD5 = "f91f984acadd75e0c1400aaadcb94c35"
LICENCE = "Public"
EXPECTED_SHAPE = (22784, 16)


def cache_path() -> Path:
    hits = list(Path(get_data_home()).glob("openml/**/house_16H.arff.gz"))
    assert len(hits) == 1, f"expected one cached ARFF, got {hits}"
    return hits[0]


def cache_sha256() -> str:
    """sha256 of the cached gzip container. Machine-local: gzip framing varies."""
    h = hashlib.sha256()
    with open(cache_path(), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def payload_sha256() -> str:
    """sha256 of the decompressed ARFF payload.

    The container bytes depend on how a client re-fetches and re-compresses the
    file, so they are not comparable across machines. The payload is the
    dataset, and it is what the published OpenML MD5 pins.
    """
    h = hashlib.sha256()
    with gzip.open(cache_path(), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_house() -> tuple[np.ndarray, np.ndarray, dict]:
    b = fetch_openml(name=NAME, version=VERSION, as_frame=False, parser="auto")
    assert str(b.details.get("id")) == str(DATA_ID), b.details.get("id")
    assert b.details.get("md5_checksum") == OPENML_MD5, b.details.get("md5_checksum")
    X = np.asarray(b.data, dtype=float)
    y = np.asarray(b.target, dtype=float)
    assert X.shape == EXPECTED_SHAPE, X.shape
    assert not np.isnan(X).any() and not np.isnan(y).any()
    meta = {
        "name": NAME,
        "source": "OpenML",
        "data_id": DATA_ID,
        "version": VERSION,
        "openml_md5": OPENML_MD5,
        "sha256_download_bytes": cache_sha256(),
        "sha256_arff_payload": payload_sha256(),
        "licence": b.details.get("licence"),
        "fetch_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return X, y, meta
