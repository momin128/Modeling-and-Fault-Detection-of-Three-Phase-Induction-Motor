"""Compare the regenerated datasets with the published ones (per-class statistics, as in Fig. 12)."""
import pandas as pd, numpy as np
SRC = "../data"  # published datasets of this repository
cols = ["is_a(rms)", "is_b(rms)", "is_c(rms)", "speed(rpm)", "torque(nm)", "is(a)"]
rows = []
for ds in ["stator", "rotor"]:
    pub = pd.read_csv(f"{SRC}/All_{ds}_csv.csv", encoding="utf-8-sig")
    gen = pd.read_csv(f"generated/All_{ds}_csv.csv")
    for lab in [0, 1, 2]:
        if ds == "rotor" and lab == 0:
            continue
        name = {0: "healthy", 1: f"{ds} 15%", 2: f"{ds} 25%"}[lab]
        a, b = pub[pub.Target == lab], gen[gen.Target == lab]
        for c in cols:
            for stat in ["mean", "std", "max"] if c != "is(a)" else ["max"]:
                x, y = getattr(a[c], stat)(), getattr(b[c], stat)()
                rows.append([name, c, stat, round(x, 2), round(y, 2), round(y - x, 2)])
        print(f"{name}: published n={len(a)}, regenerated n={len(b)}")
df = pd.DataFrame(rows, columns=["case", "signal", "stat", "published", "regenerated", "difference"])
df.to_csv("results/comparison_with_published.csv", index=False)
print(df[df.stat != "max"].to_string(index=False))
