"""Shared data loading, splitting and metrics for the induction-motor fault classifiers.

Section V of the paper: 8 features, 3 classes, shuffled 70/30 split,
StandardScaler fitted on the training set only.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, confusion_matrix, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, label_binarize

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT = ROOT / "results" / "three_class"
OUT.mkdir(parents=True, exist_ok=True)
SEED = 42
FEATURES = ["is(a)", "is(b)", "is(c)", "is_a(rms)", "is_b(rms)", "is_c(rms)",
            "speed(rpm)", "torque(nm)"]
CLASSES = [0, 1, 2]


def load(dataset):
    """dataset: 'stator' or 'rotor'. Returns scaled X_train, X_test, y_train, y_test."""
    df = pd.read_csv(DATA_DIR / f"All_{dataset}_csv.csv", encoding="utf-8-sig")
    X = df[FEATURES].values.astype(np.float64)
    y = df["Target"].values.astype(int)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.30, random_state=SEED, shuffle=True, stratify=y)
    sc = StandardScaler().fit(X_tr)
    return sc.transform(X_tr), sc.transform(X_te), y_tr, y_te


def evaluate(y_true, y_pred, scores):
    """scores: (n, 3) class scores/probabilities used for ROC-AUC (one-vs-rest)."""
    yb = label_binarize(y_true, classes=CLASSES)
    per_class_auc = [float(roc_auc_score(yb[:, i], scores[:, i])) for i in range(3)]
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro")),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro")),
        "precision_micro": float(precision_score(y_true, y_pred, average="micro")),
        "recall_micro": float(recall_score(y_true, y_pred, average="micro")),
        "roc_auc_micro": float(roc_auc_score(yb, scores, average="micro")),
        "roc_auc_macro": float(np.mean(per_class_auc)),
        "roc_auc_per_class": per_class_auc,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=CLASSES).tolist(),
    }


def save(model, dataset, metrics, extra=None, curve=None):
    rec = {"model": model, "dataset": dataset, "metrics": metrics, **(extra or {})}
    if curve is not None:
        rec["learning_curve"] = curve
    path = OUT / f"{model}_{dataset}.json"
    path.write_text(json.dumps(rec, indent=2))
    print(f"[{model}/{dataset}] acc={metrics['accuracy']:.4f} "
          f"P={metrics['precision_macro']:.4f} R={metrics['recall_macro']:.4f} "
          f"AUCmicro={metrics['roc_auc_micro']:.4f} -> {path.name}", flush=True)


def sklearn_learning_curve(est, X, y, n_jobs=-1):
    from sklearn.model_selection import learning_curve
    sizes, tr, te = learning_curve(est, X, y, cv=5, n_jobs=n_jobs,
                                   train_sizes=np.linspace(0.1, 1.0, 6),
                                   shuffle=True, random_state=SEED)
    return {"x": sizes.tolist(), "x_label": "Training samples",
            "train": tr.mean(1).tolist(), "test": te.mean(1).tolist()}


def subsample(X, y, n, seed=SEED):
    if n >= len(y):
        return X, y
    idx, _ = train_test_split(np.arange(len(y)), train_size=n, stratify=y, random_state=seed)
    return X[idx], y[idx]


os.environ.setdefault("PYTHONHASHSEED", str(SEED))
