"""Builds Figs. 14–18 and the comparison table against the manuscript's Tables 6/7."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import OUT

MODELS = [("ANN", "ANN"), ("HPSO_SVM", "HPSO+SVM"), ("NB", "NB"), ("SOGA_DT", "SOGA+DT")]
FIG = OUT / "figures"
FIG.mkdir(exist_ok=True)
LABELS = ["Normal", "15% fault", "25% fault"]

# Manuscript Tables 6 and 7: accuracy, recall, precision, ROC-AUC
PAPER = {
    "stator": {"ANN": (0.9958, 0.9949, 0.9966, 0.9993), "NB": (0.9790, 0.9790, 0.9790, 0.9961),
               "HPSO_SVM": (0.9997, 0.9996, 0.9997, 1.0000), "SOGA_DT": (0.9995, 0.9994, 0.9994, 0.9998)},
    "rotor": {"ANN": (0.9983, 0.9979, 0.9981, 0.9999), "NB": (0.8820, 0.8820, 0.8820, 0.9815),
              "HPSO_SVM": (0.9998, 0.9998, 0.9998, 1.0000), "SOGA_DT": (0.9930, 0.9916, 0.9915, 0.9988)},
}

res = {}
for ds in ("stator", "rotor"):
    for key, _ in MODELS:
        p = OUT / f"{key}_{ds}.json"
        if p.exists():
            res[(key, ds)] = json.loads(p.read_text())

# Comparison table
rows = []
for ds in ("stator", "rotor"):
    for key, name in MODELS:
        r = res.get((key, ds))
        pa = PAPER[ds][key]
        if r is None:
            continue
        m = r["metrics"]
        new = (m["accuracy"], m["recall_macro"], m["precision_macro"], m["roc_auc_micro"])
        row = {"dataset": ds, "model": name}
        for lab, a, b in zip(("Accuracy", "Recall", "Precision", "ROC-AUC"), pa, new):
            row[f"{lab} paper"] = a
            row[f"{lab} rerun"] = round(b, 4)
        rows.append(row)
cmp_df = pd.DataFrame(rows)
cmp_df.to_csv(OUT / "comparison_with_paper.csv", index=False)
print(cmp_df.to_string(index=False))

# Figs. 14/15 confusion matrices, 16/17 learning curves
for ds, cm_fig, lc_fig in (("stator", 14, 16), ("rotor", 15, 17)):
    fig, axes = plt.subplots(2, 2, figsize=(10, 9))
    for ax, (key, name), tag in zip(axes.flat, MODELS, "abcd"):
        r = res.get((key, ds))
        if r is None:
            ax.axis("off"); continue
        cm = np.array(r["metrics"]["confusion_matrix"])
        ax.imshow(cm, cmap="Blues")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{cm[i, j]}", ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
        ax.set_xticks(range(3), LABELS); ax.set_yticks(range(3), LABELS)
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
        ax.set_title(f"({tag}) {name}")
    fig.suptitle(f"Fig. {cm_fig}. Confusion matrices, {ds} dataset (rerun)")
    fig.tight_layout(); fig.savefig(FIG / f"fig{cm_fig}_confusion_{ds}.png", dpi=200); plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for ax, (key, name), tag in zip(axes.flat, MODELS, "abcd"):
        r = res.get((key, ds))
        if r is None or "learning_curve" not in r:
            ax.axis("off"); continue
        lc = r["learning_curve"]
        ax.plot(lc["x"], lc["train"], "o-", label="Training")
        ax.plot(lc["x"], lc["test"], "s--", label=lc.get("test_label", "Cross-validation"))
        ax.set_xlabel(lc["x_label"]); ax.set_ylabel("Accuracy"); ax.set_title(f"({tag}) {name}")
        ax.grid(alpha=0.3); ax.legend()
    fig.suptitle(f"Fig. {lc_fig}. Learning curves, {ds} dataset (rerun)")
    fig.tight_layout(); fig.savefig(FIG / f"fig{lc_fig}_learning_{ds}.png", dpi=200); plt.close(fig)

# Fig. 18 radar
metrics = ["Accuracy", "Precision", "Recall", "ROC-AUC"]
ang = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist() + [0]
fig, axes = plt.subplots(1, 2, figsize=(12, 6), subplot_kw={"polar": True})
for ax, ds in zip(axes, ("stator", "rotor")):
    for key, name in MODELS:
        r = res.get((key, ds))
        if r is None:
            continue
        m = r["metrics"]
        v = [m["accuracy"], m["precision_macro"], m["recall_macro"], m["roc_auc_micro"]]
        ax.plot(ang, v + v[:1], label=name); ax.fill(ang, v + v[:1], alpha=0.1)
    ax.set_xticks(ang[:-1], metrics); ax.set_ylim(0.85, 1.0); ax.set_title(ds.capitalize())
axes[1].legend(loc="lower right", bbox_to_anchor=(1.3, 0))
fig.suptitle("Fig. 18. Classification performance (rerun)")
fig.tight_layout(); fig.savefig(FIG / "fig18_radar.png", dpi=200); plt.close(fig)
print("figures ->", FIG)
