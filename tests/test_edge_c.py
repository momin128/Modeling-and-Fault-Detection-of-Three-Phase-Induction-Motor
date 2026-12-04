"""The exported C classifiers reproduce their stored predictions.

The decision-tree arrays are read from the generated C files and evaluated in NumPy with the
same float32 feature code, so this test needs no C compiler. If gcc/cc is available, every C file
(including the MLP) is also compiled and run.
"""
import re
import shutil
import subprocess

import numpy as np
import pytest

EDGE = "results/nine_class/edge_c"
DEPTHS = [4, 6, 8, 10, 12, 16, 20]


def load_raw(root):
    buf = (root / EDGE / "test_raw.bin").read_bytes()
    n = int(np.frombuffer(buf[:4], np.int32)[0])
    return np.frombuffer(buf[4:], np.float32).reshape(n, 8)


def features(r):
    """float32 copy of compute_features() in the C files."""
    f32 = np.float32
    ia, ib, ic, Ia, Ib, Ic, n, T = (r[:, k] for k in range(8))
    alpha = f32(2.0 / 3.0) * (ia - f32(0.5) * ib - f32(0.5) * ic)
    beta = (ib - ic) / f32(1.7320508)
    Im = (Ia + Ib + Ic) / f32(3.0)
    da, db, dc = Ia / Im - f32(1), Ib / Im - f32(1), Ic / Im - f32(1)
    u = np.maximum(np.maximum(np.abs(da), np.abs(db)), np.abs(dc))
    extra = [np.sqrt(alpha * alpha + beta * beta), Im, da, db, dc, u,
             (f32(3000) - n) / f32(3000), T / Im]
    return np.column_stack([r] + extra).astype(np.float32)


def c_array(src, name, dtype):
    body = re.search(rf"\b{name}\[\d+\] = \{{(.*?)\}};", src, re.S).group(1)
    return np.array([v.rstrip("f") for v in body.split(",")], dtype=dtype)


@pytest.mark.parametrize("depth", DEPTHS)
def test_decision_tree_c_matches_stored_predictions(root, depth):
    src = (root / EDGE / f"dt_depth{depth}.c").read_text()
    feat, thr = c_array(src, "feat", np.int64), c_array(src, "thr", np.float32)
    left, right, cls = (c_array(src, k, np.int64) for k in ("left", "right", "cls"))
    X = features(load_raw(root))
    node = np.zeros(len(X), np.int64)
    for _ in range(depth + 1):
        inner = left[node] >= 0
        go_left = X[np.arange(len(X)), np.where(inner, feat[node], 0)] <= thr[node]
        node = np.where(inner, np.where(go_left, left[node], right[node]), node)
    stored = np.fromfile(root / EDGE / f"dt_depth{depth}_pred.bin", dtype=np.int32)
    assert len(stored) == len(X)
    assert (cls[node] == stored).mean() >= 0.9999


@pytest.mark.skipif(not (shutil.which("gcc") or shutil.which("cc")), reason="no C compiler")
@pytest.mark.parametrize("name", [f"dt_depth{d}" for d in DEPTHS] + ["mlp_16_16"])
def test_compiled_c(root, tmp_path, name):
    cc = shutil.which("gcc") or shutil.which("cc")
    exe = tmp_path / name
    subprocess.run([cc, "-O2", "-o", str(exe), str(root / EDGE / f"{name}.c"), "-lm"], check=True)
    out = tmp_path / "pred.bin"
    subprocess.run([str(exe), str(root / EDGE / "test_raw.bin"), str(out), "1"], check=True,
                   capture_output=True)
    stored = np.fromfile(root / EDGE / f"{name}_pred.bin", dtype=np.int32)
    assert (np.fromfile(out, dtype=np.int32) == stored).mean() >= 0.9999
