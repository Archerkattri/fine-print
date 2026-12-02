"""Record the ONE OpenML selection set (V4 D3/D4) -> selection/OPENML.md."""
from pathlib import Path

import mapie
import numpy
import sklearn

from fineprint.openml_house import load_house
from fineprint.prospective import prospective_splits

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    X, y, meta = load_house()
    splits = prospective_splits(7, len(X))
    rep = (
        "# OpenML selection record (V4 D3/D4)\n\n"
        f"- dataset name: {meta['name']}\n"
        f"- source: {meta['source']}\n"
        f"- data_id: {meta['data_id']}; version: {meta['version']}\n"
        f"- openml_md5 (ARFF, published): {meta['openml_md5']}\n"
        f"- sha256(ARFF payload, decompressed): {meta['sha256_arff_payload']}\n"
        f"- sha256(cached ARFF.gz container; machine-local): "
        f"{meta['sha256_download_bytes']}\n"
        f"- sha256(prospective split indices, seed 7): {splits['sha256']}\n"
        f"- prospective split sizes: "
        f"{{{', '.join(f'{k}={len(splits[k])}' for k in ('dev', 'select', 'calibration', 'final'))}}}\n"
        f"- shape: {X.shape}; target range: [{float(y.min()):.3g}, {float(y.max()):.3g}]\n"
        f"- sklearn/{sklearn.__version__} mapie/{mapie.__version__} "
        f"numpy/{numpy.__version__}\n"
        f"- license: {meta['licence']}\n"
        f"- created_at: {meta['fetch_utc']}\n"
        "- rejected: OpenML 'california' (43979) is the tabular-benchmark "
        "CLASSIFICATION transform (binarized target) — unsuitable for the "
        "regression protocol.\n")
    (ROOT / "selection" / "OPENML.md").write_text(
        rep, encoding="utf-8", newline="\n")
    print(rep)


if __name__ == "__main__":
    main()
