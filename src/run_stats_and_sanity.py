"""Fig. 12 statistics (max/min/mean/std per feature per class) and a 1-nearest-neighbour baseline.

1-NN check: if a 1-nearest-neighbour classifier (no learning at all) scores ~100% on
the shuffled split, the test rows have near-duplicates in the training set and the
high scores of all models mostly reflect that, not generalisation.
"""
import json

import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.neighbors import KNeighborsClassifier

from common import DATA_DIR, FEATURES, OUT, load

rows = []
for ds in ("stator", "rotor"):
    df = pd.read_csv(DATA_DIR / f"All_{ds}_csv.csv", encoding="utf-8-sig")
    for c, g in df.groupby("Target"):
        for f in FEATURES:
            s = g[f]
            rows.append({"dataset": ds, "class": c, "feature": f, "max": s.max(),
                         "min": s.min(), "mean": s.mean(), "std": s.std(), "n": len(s)})
stats = pd.DataFrame(rows)
stats.round(3).to_csv(OUT / "fig11_statistics.csv", index=False)
print(stats.round(2).to_string(index=False))

knn = {}
for ds in ("stator", "rotor"):
    X_tr, X_te, y_tr, y_te = load(ds)
    m = KNeighborsClassifier(n_neighbors=1, n_jobs=-1).fit(X_tr, y_tr)
    dist, _ = m.kneighbors(X_te)
    knn[ds] = {"accuracy_1nn": float(accuracy_score(y_te, m.predict(X_te))),
               "median_nn_distance_scaled": float(pd.Series(dist[:, 0]).median())}
    print(ds, knn[ds])
(OUT / "sanity_1nn.json").write_text(json.dumps(knn, indent=2))
