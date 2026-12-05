"""The stored results agree with each other and with the tables in the README."""
import json

import pandas as pd
import pytest

MODELS = {"ANN": "ANN", "HPSO_SVM": "HPSO+SVM", "NB": "NB", "SOGA_DT": "SOGA+DT"}


@pytest.mark.parametrize("ds", ["stator", "rotor"])
@pytest.mark.parametrize("key", list(MODELS))
def test_three_class_json_matches_comparison(root, ds, key):
    rec = json.loads((root / f"results/three_class/{key}_{ds}.json").read_text())
    m = rec["metrics"]
    cmp_ = pd.read_csv(root / "results/three_class/results_summary.csv")
    row = cmp_[(cmp_.dataset == ds) & (cmp_.model == MODELS[key])].iloc[0]
    assert row["Accuracy"] == pytest.approx(m["accuracy"], abs=6e-5)
    assert row["ROC-AUC"] == pytest.approx(m["roc_auc_macro"], abs=6e-5)
    cm = m["confusion_matrix"]
    assert sum(map(sum, cm)) == 65_928          # 30 % of 219,760
    assert sum(cm[i][i] for i in range(3)) / 65_928 == pytest.approx(m["accuracy"])


def test_nine_class_table(root):
    df = pd.read_csv(root / "results/nine_class/A_B_model_feature_comparison.csv")
    acc = df.set_index(["features", "model"])["accuracy"]
    assert acc["Raw + Physics (16)", "DT"] == pytest.approx(0.9996, abs=5e-5)
    assert acc["Raw (8)", "SVM"] == pytest.approx(0.9987, abs=5e-5)
    assert acc["Raw + Physics (16)", "NB"] == pytest.approx(0.9414, abs=5e-5)
    assert acc["Raw (8)", "ANN"] == pytest.approx(0.8870, abs=5e-5)
    assert acc["Physics (8)", "ANN"] == pytest.approx(0.9727, abs=5e-5)
    assert acc["Raw + Physics (16)", "ANN"] == pytest.approx(0.9867, abs=5e-5)


def test_one_nn_baseline(root):
    for ds, acc in (("stator", 0.9996), ("rotor", 0.9999)):
        rec = json.loads((root / "results/three_class/sanity_1nn.json").read_text())[ds]
        assert rec["accuracy_1nn"] == pytest.approx(acc, abs=5e-5)


def test_edge_table(root):
    df = pd.read_csv(root / "results/nine_class/C_edge_deployment.csv").set_index("model")
    assert df.loc["DT depth 8", "flash_kB"] == pytest.approx(1.42, abs=0.005)
    assert df.loc["DT depth 8", "accuracy_c"] == pytest.approx(0.9983, abs=5e-5)
    assert (df["c_python_agreement"] >= 0.9999).all()
