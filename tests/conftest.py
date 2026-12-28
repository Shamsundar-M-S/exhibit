import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CASES = sorted((ROOT / "cases").iterdir())


@pytest.fixture(scope="session")
def results(tmp_path_factory):
    """Every published case, investigated once."""
    from exhibit.investigate import investigate
    out = tmp_path_factory.mktemp("packages")
    return {c.name: (investigate(c, out), out / c.name) for c in CASES}


@pytest.fixture
def case_copy(tmp_path):
    def make(name):
        return Path(shutil.copytree(ROOT / "cases" / name, tmp_path / "in" / name))
    return make


@pytest.fixture
def truth():
    return lambda name: json.loads((ROOT / "platform_sim" / "answers" / f"{name}.json").read_text("utf-8"))
