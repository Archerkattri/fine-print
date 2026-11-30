"""OpenML house_16H selection: loader pins + prospective mechanics."""

from fineprint.openml_house import (
    EXPECTED_SHAPE,
    OPENML_MD5,
    cache_sha256,
    load_house,
    payload_sha256,
)
from fineprint.prospective import CANDIDATES, run_prospective


def test_house_loader_pins():
    X, y, meta = load_house()
    assert X.shape == EXPECTED_SHAPE == (22784, 16)
    assert meta["openml_md5"] == OPENML_MD5
    assert meta["licence"] == "Public"
    assert meta["sha256_download_bytes"] == cache_sha256()
    assert meta["sha256_arff_payload"] == payload_sha256()


def test_openml_record_present_and_matching():
    from pathlib import Path

    rec = Path(__file__).resolve().parent.parent / "selection" / "OPENML.md"
    assert rec.exists(), "run scripts/record_openml_hashes.py"
    text = rec.read_text()
    # The payload hash is comparable across machines; the gzip container hash
    # is not, so the record labels it machine-local and this test does not
    # require the local container bytes to equal it.
    assert OPENML_MD5 in text
    assert payload_sha256() in text
    assert "sha256(cached ARFF.gz container; machine-local)" in text


def test_prospective_house_mechanics():
    out = run_prospective(dataset="house_16H")
    assert out["dataset"] == "house_16H"
    assert out["winner"] in CANDIDATES
    assert out["final"]["n_test"] == out["n"]["final"] > 1000
    assert 0.0 <= out["final"]["coverage"] <= 1.0
    assert out["final"]["mean_width"] > 0
