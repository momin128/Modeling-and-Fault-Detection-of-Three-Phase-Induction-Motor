"""Binary PSO feature selection + polynomial-kernel SVM (manuscript Sec. V-B).

Swarm 500 particles x 200 iterations with the paper's c1/c2/w per dataset.
Fitness = 1 - 5-fold CV accuracy of SVC(poly, degree 3, C=1, coef0=5.001,
gamma='auto'); masks with no features or all features get fitness 1.0.

Practical deviation: with 8 features there are only 254 valid masks, so fitness is
cached per mask, and each fitness CV runs on a stratified 10k-row subsample of the
training set (5-fold SVM on 150k rows x 254 masks is not feasible). A small grid
search then refines C/degree/coef0 and the final SVM is trained on the full
training set.
"""
import sys
import time

import numpy as np
from sklearn.model_selection import GridSearchCV, cross_val_score
from sklearn.svm import SVC

from common import SEED, evaluate, load, save, sklearn_learning_curve, subsample

ds = sys.argv[1]
FIT_N = int(sys.argv[2]) if len(sys.argv) > 2 else 10_000
FINAL_N = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
PARAMS = {"stator": dict(c1=0.5, c2=0.3, w=0.9), "rotor": dict(c1=0.9, c2=0.8, w=0.4)}[ds]
N_PART, N_ITER, D = 500, 200, 8

X_tr, X_te, y_tr, y_te = load(ds)
Xs, ys = subsample(X_tr, y_tr, FIT_N)
# max_iter cap: subsets of only the raw instantaneous currents are not separable and
# libsvm otherwise never converges on them (they would hang the swarm).
import warnings
from sklearn.exceptions import ConvergenceWarning
warnings.filterwarnings("ignore", category=ConvergenceWarning)
base_svm = dict(kernel="poly", degree=3, C=1.0, coef0=5.001, gamma="auto", max_iter=200_000)
cache = {}


def fitness(mask):
    key = tuple(int(b) for b in mask)
    if sum(key) in (0, D):
        return 1.0
    if key not in cache:
        cols = np.flatnonzero(mask)
        acc = cross_val_score(SVC(**base_svm), Xs[:, cols], ys, cv=5, n_jobs=5).mean()
        cache[key] = 1.0 - acc
    return cache[key]


rng = np.random.default_rng(SEED)
pos = (rng.random((N_PART, D)) < 0.5).astype(int)
vel = rng.uniform(-1, 1, (N_PART, D))
pbest = pos.copy()
pbest_f = np.array([fitness(p) for p in pos])
g = pbest_f.argmin()
gbest, gbest_f = pbest[g].copy(), pbest_f[g]
history = []
t0 = time.time()
for it in range(N_ITER):
    r1, r2 = rng.random((N_PART, D)), rng.random((N_PART, D))
    vel = PARAMS["w"] * vel + PARAMS["c1"] * r1 * (pbest - pos) + PARAMS["c2"] * r2 * (gbest - pos)
    vel = np.clip(vel, -4, 4)
    pos = (rng.random((N_PART, D)) < 1 / (1 + np.exp(-vel))).astype(int)
    f = np.array([fitness(p) for p in pos])
    better = f < pbest_f
    pbest[better], pbest_f[better] = pos[better], f[better]
    if pbest_f.min() < gbest_f:
        g = pbest_f.argmin()
        gbest, gbest_f = pbest[g].copy(), pbest_f[g]
    history.append(float(gbest_f))
    if it % 20 == 0 or it == N_ITER - 1:
        print(f"iter {it:3d} gbest_err={gbest_f:.5f} mask={gbest.tolist()} "
              f"masks_evaluated={len(cache)} t={time.time()-t0:.0f}s", flush=True)

cols = np.flatnonzero(gbest)
grid = {"C": [0.1, 1, 10], "degree": [2, 3], "coef0": [1, 5.001]}
Xg, yg = subsample(X_tr[:, cols], y_tr, 20_000, seed=SEED + 1)
gs = GridSearchCV(SVC(kernel="poly", gamma="auto", max_iter=1_000_000), grid, cv=5, n_jobs=-1).fit(Xg, yg)
print("grid best", gs.best_params_, gs.best_score_, flush=True)

Xf, yf = subsample(X_tr[:, cols], y_tr, FINAL_N, seed=SEED + 2)
t1 = time.time()
final = SVC(kernel="poly", gamma="auto", cache_size=4000, decision_function_shape="ovr",
            **gs.best_params_).fit(Xf, yf)
print(f"final SVM trained on {len(yf)} rows in {time.time()-t1:.0f}s", flush=True)
scores = final.decision_function(X_te[:, cols])
metrics = evaluate(y_te, final.predict(X_te[:, cols]), scores)
curve = sklearn_learning_curve(SVC(kernel="poly", gamma="auto", **gs.best_params_), Xg, yg)
save("HPSO_SVM", ds, metrics,
     {"selected_features": cols.tolist(), "gbest_cv_error": float(gbest_f),
      "grid_best": gs.best_params_, "fitness_subsample": FIT_N,
      "final_train_rows": int(len(yf)), "pso_history": history,
      "pso_params": PARAMS}, curve)
