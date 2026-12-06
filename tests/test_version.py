"""Release metadata: one version source and a licence that ships."""

import re
import tomllib
from pathlib import Path

import fineprint

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def test_version_has_one_source():
    project = PYPROJECT["project"]
    assert "version" not in project, "a static version reintroduces the drift defect"
    assert project["dynamic"] == ["version"]
    attr = PYPROJECT["tool"]["setuptools"]["dynamic"]["version"]["attr"]
    assert attr == "fineprint.__version__"


def test_version_is_pep440():
    assert re.fullmatch(r"\d+\.\d+\.\d+", fineprint.__version__)


def test_licence_metadata_and_file():
    assert PYPROJECT["project"]["license"] == "MIT"
    assert (ROOT / "LICENSE").is_file()
