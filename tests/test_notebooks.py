"""Notebooks are valid and load the data from this repository."""
import json

import pytest

NOTEBOOKS = ["01_three_class_fault_classification.ipynb", "02_phase_aware_physics_xai_edge.ipynb"]


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_notebook(root, name):
    nb = json.loads((root / "notebooks" / name).read_text(encoding="utf-8"))
    src = "\n".join(c["source"] if isinstance(c["source"], str) else "".join(c["source"])
                    for c in nb["cells"])
    assert nb["nbformat"] == 4
    assert "raw.githubusercontent.com/momin128/Modeling-and-Fault-Detection" in src
    assert "gdown" not in src and "DRIVE_IDS" not in src
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            s = c["source"] if isinstance(c["source"], str) else "".join(c["source"])
            if not s.lstrip().startswith(("!", "%")):
                compile(s, name, "exec")
