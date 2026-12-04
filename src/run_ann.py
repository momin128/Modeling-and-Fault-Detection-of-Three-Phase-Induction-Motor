"""Feed-forward ANN as described in manuscript Sec. V-A.

8 inputs -> 64-128-322-160 ReLU (L2=0.01, dropout 0.6 after each) -> 3 softmax.
Adam, categorical cross-entropy, 10 epochs, batch 32, early stopping (patience 3,
restore best weights). 20% of the training set is held out for early stopping.
Layer size 322 is taken literally from the manuscript (possibly a typo for 32).
"""
import os
import sys

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
import numpy as np
import tensorflow as tf
from tensorflow import keras

from common import SEED, evaluate, load, save

ds = sys.argv[1]
keras.utils.set_random_seed(SEED)
X_tr, X_te, y_tr, y_te = load(ds)
Y_tr = keras.utils.to_categorical(y_tr, 3)

reg = keras.regularizers.l2(0.01)
model = keras.Sequential([keras.Input(shape=(8,))])
for units in (64, 128, 322, 160):
    model.add(keras.layers.Dense(units, activation="relu", kernel_regularizer=reg))
    model.add(keras.layers.Dropout(0.6))
model.add(keras.layers.Dense(3, activation="softmax"))
model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])

es = keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True)
hist = model.fit(X_tr, Y_tr, epochs=10, batch_size=32, validation_split=0.2,
                 callbacks=[es], verbose=2)
proba = model.predict(X_te, batch_size=4096, verbose=0)
metrics = evaluate(y_te, proba.argmax(1), proba)
curve = {"x": list(range(1, len(hist.history["accuracy"]) + 1)), "x_label": "Epoch",
         "train": hist.history["accuracy"], "test": hist.history["val_accuracy"],
         "test_label": "Validation"}
save("ANN", ds, metrics, {"epochs_run": len(hist.history["accuracy"])}, curve)
