"""Integrity of the published datasets."""
import hashlib

import pandas as pd
import pytest

SHA256 = {
    "stator": "657deae92a86da3fb8aabf368f00ef863b3345f00864c140313d5c79833ac17d",
    "rotor": "b533142b24941f33050084e61cc06a660e6d7cf24bc26322c746a62b3d51dfe2",
}
COLUMNS = ["is(a)", "is(b)", "is(c)", "is_a(rms)", "is_b(rms)", "is_c(rms)",
           "speed(rpm)", "torque(nm)", "Target"]


@pytest.fixture(scope="module", params=["stator", "rotor"])
def dataset(request, root):
    path = root / "data" / f"All_{request.param}_csv.csv"
    return request.param, path, pd.read_csv(path, encoding="utf-8-sig")


def test_checksum(dataset):
    name, path, _ = dataset
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA256[name]


def test_columns_and_classes(dataset):
    _, _, df = dataset
    assert list(df.columns) == COLUMNS
    assert df["Target"].value_counts().sort_index().to_dict() == {0: 99_750, 1: 60_005, 2: 60_005}
    assert not df.isna().any().any()


def test_healthy_operating_point(dataset):
    _, _, df = dataset
    h = df[df["Target"] == 0]
    assert h["speed(rpm)"].mean() == pytest.approx(2901.5, abs=0.5)
    assert h["torque(nm)"].mean() == pytest.approx(165.1, abs=0.5)
    assert h[["is_a(rms)", "is_b(rms)", "is_c(rms)"]].mean().between(79, 81).all()


def test_healthy_class_shared(root):
    a = pd.read_csv(root / "data/All_stator_csv.csv", encoding="utf-8-sig")
    b = pd.read_csv(root / "data/All_rotor_csv.csv", encoding="utf-8-sig")
    cols = COLUMNS
    ha = a[a.Target == 0].sort_values(cols).reset_index(drop=True)
    hb = b[b.Target == 0].sort_values(cols).reset_index(drop=True)
    pd.testing.assert_frame_equal(ha, hb)
