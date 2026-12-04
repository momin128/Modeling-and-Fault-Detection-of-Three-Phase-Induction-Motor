"""Self-organising GA feature selection + Decision Tree (manuscript Sec. V-D).

Searches the paper's configuration space: individuals {100, 500}, generations
{50, 100, 150}, mutation rate {0.05, 0.1, 0.2}, selected features {4, 5, 6}.
Fitness = 5-fold CV accuracy (training set) of DecisionTree(gini, max_depth=20,
max_features='log2'). Self-organisation (Eq. 46): each individual's mutation rate
scales with how far its fitness is from the generation's best, so the best are kept
and the weakest explore the most. Fitness is cached per feature mask.
"""
import itertools
import sys
import time

import numpy as np
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier

from common import SEED, evaluate, load, save, sklearn_learning_curve

ds = sys.argv[1]
X_tr, X_te, y_tr, y_te = load(ds)
D = 8
cache = {}


def dt():
    return DecisionTreeClassifier(criterion="gini", max_depth=20, max_features="log2",
                                  random_state=SEED)


def fitness(mask):
    key = tuple(mask)
    if key not in cache:
        cache[key] = cross_val_score(dt(), X_tr[:, np.flatnonzero(mask)], y_tr,
                                     cv=5, n_jobs=5).mean()
    return cache[key]


def random_mask(rng, k):
    m = np.zeros(D, int)
    m[rng.choice(D, k, replace=False)] = 1
    return m


def repair(m, k, rng):
    on, off = np.flatnonzero(m), np.flatnonzero(m == 0)
    if len(on) > k:
        m[rng.choice(on, len(on) - k, replace=False)] = 0
    elif len(on) < k:
        m[rng.choice(off, k - len(on), replace=False)] = 1
    return m


def run_ga(n_ind, n_gen, mut, k, seed):
    rng = np.random.default_rng(seed)
    pop = [random_mask(rng, k) for _ in range(n_ind)]
    for _ in range(n_gen):
        f = np.array([fitness(p) for p in pop])
        fmax, fmin = f.max(), f.min()
        order = np.argsort(-f)
        new = [pop[order[0]].copy()]  # elitism
        while len(new) < n_ind:
            a, b = (pop[max(rng.choice(n_ind, 3), key=lambda i: f[i])] for _ in range(2))
            child = repair(np.where(rng.random(D) < 0.5, a, b), k, rng)
            # Eq. 46: adaptive mutation, larger for weaker parents
            pf = (fitness(a) + fitness(b)) / 2
            rate = mut * (fmax - pf) / (fmax - fmin + 1e-12) if fmax > fmin else mut
            if rng.random() < max(rate, 0.01):
                on, off = np.flatnonzero(child), np.flatnonzero(child == 0)
                child[rng.choice(on)], child[rng.choice(off)] = 0, 1
            new.append(child)
        pop = new
    f = np.array([fitness(p) for p in pop])
    return pop[int(f.argmax())], float(f.max())


t0 = time.time()
results = []
for n_ind, n_gen, mut, k in itertools.product([100, 500], [50, 100, 150], [0.05, 0.1, 0.2], [4, 5, 6]):
    best, bf = run_ga(n_ind, n_gen, mut, k, SEED)
    results.append({"individuals": n_ind, "generations": n_gen, "mutation": mut,
                    "n_features": k, "cv_acc": bf, "mask": best.tolist()})
    print(f"{n_ind=} {n_gen=} {mut=} {k=} cv_acc={bf:.5f} mask={best.tolist()} "
          f"cache={len(cache)} t={time.time()-t0:.0f}s", flush=True)

best = max(results, key=lambda r: r["cv_acc"])  # first config reaching the top score
cols = np.flatnonzero(best["mask"])
model = dt().fit(X_tr[:, cols], y_tr)
proba = model.predict_proba(X_te[:, cols])
metrics = evaluate(y_te, proba.argmax(1), proba)
save("SOGA_DT", ds, metrics,
     {"best_config": best, "selected_features": cols.tolist(), "all_configs": results},
     sklearn_learning_curve(dt(), X_tr[:, cols], y_tr))
