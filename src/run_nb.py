"""Gaussian Naive Bayes inside Bagging, wrapped in One-vs-Rest (Section V-C of the paper)."""
import sys

from sklearn.ensemble import BaggingClassifier
from sklearn.model_selection import GridSearchCV
from sklearn.multiclass import OneVsRestClassifier
from sklearn.naive_bayes import GaussianNB

from common import SEED, evaluate, load, save, sklearn_learning_curve

ds = sys.argv[1]
X_tr, X_te, y_tr, y_te = load(ds)
base = OneVsRestClassifier(BaggingClassifier(GaussianNB(), n_estimators=10, random_state=SEED))
gs = GridSearchCV(base, {"estimator__estimator__var_smoothing": [1e-9, 1e-7, 1e-5]},
                  cv=5, n_jobs=-1).fit(X_tr, y_tr)
m = gs.best_estimator_
proba = m.predict_proba(X_te)
metrics = evaluate(y_te, proba.argmax(1), proba)
save("NB", ds, metrics, {"best_params": gs.best_params_},
     sklearn_learning_curve(m, X_tr, y_tr))
