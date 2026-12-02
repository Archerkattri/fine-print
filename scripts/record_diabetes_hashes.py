"""Record diabetes selection hashes (exec-support D1): bundled bytes +
loaded arrays + split indices + venv freeze. Run once per selection.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import sklearn.datasets.data as skdata
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
SEL = ROOT / "selection"


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha_arr(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def main() -> None:
    SEL.mkdir(exist_ok=True)
    data_dir = Path(skdata.__path__[0])
    csvs = sorted(data_dir.glob("diabetes_*.csv.gz"))
    assert csvs, f"no diabetes csvs in {data_dir}"
    lines = [f"{sha_file(p)}  sklearn-bundled/{p.name}" for p in csvs]

    from sklearn.datasets import load_diabetes

    X, y = load_diabetes(return_X_y=True)
    lines.append(f"{sha_arr(X)}  loaded/X")
    lines.append(f"{sha_arr(y)}  loaded/y")
    idx = np.arange(len(y))
    _, i_rest = train_test_split(idx, test_size=0.4, random_state=0)
    i_cf, i_te = train_test_split(i_rest, test_size=0.5, random_state=1)
    lines.append(f"{sha_arr(i_cf)}  split/cal_indices")
    lines.append(f"{sha_arr(i_te)}  split/test_indices")
    (SEL / "SHA256SUMS").write_text("\n".join(lines) + "\n",
                                    encoding="utf-8", newline="\n")

    freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"],
                            capture_output=True, text=True, check=True).stdout
    (SEL / "HASHES.md").write_text(
        "# Diabetes selection hashes\n\n"
        "- source: sklearn-bundled (zero download)\n"
        "- splits: train_test_split test_size=0.4 rs=0, then 0.5 rs=1 "
        "(matches fineprint/diabetes_conformal.py)\n"
        "- bytes: see SHA256SUMS (same dir)\n\n```\n" + freeze + "```\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
