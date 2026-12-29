"""The questions behind the page, answered on the full launch set. Prints a text report."""
import statistics as st, sys
import numpy as np
from analyse import data, at, reached, open_at, months_kept, replay, auc, H

D = data(); L0 = D["launches"]; yms = D["months"]
U = [f for f in L0 if f["seen"] >= H]
print(yms[0], yms[-1], len(yms), "launches", len(L0), "with 60 months:", len(U))
print("by type", {b: sum(f["bucket"] == b for f in U) for b in ("equity", "mixed", "bond", "flexible")})
print("start assets EUR m, quartiles", [round(q / 1e6, 2) for q in np.quantile([f["assets"][0] for f in U], [.25, .5, .75, .9])])
print("alive at 60: %.0f%%" % (100 * np.mean([len(f["assets"]) > H for f in U])))
for S in (25e6, 50e6, 100e6):
    print("target %3d: ever by 60 %.1f%%, already by 12 %.1f%%, by 24 %.1f%%" % (S / 1e6, *(100 * np.mean([reached(f, S, k) for f in U]) for k in (60, 12, 24))))
print("median EUR m by age", {m: round(st.median([at(f, m) for f in U]) / 1e6, 1) for m in (0, 3, 6, 12, 18, 24, 36, 48, 60)})

for S in (50e6, 100e6):
    print("\n=== target", int(S / 1e6))
    for m in (1, 3, 6, 9, 12, 18, 24, 30, 36, 48):
        R = [f for f in U if open_at(f, m, S)]
        y = [reached(f, S) for f in R]
        a = [at(f, m) for f in R]; h = [at(f, m, "holders") for f in R]
        k = [a_ - at(f, max(0, m - 6)) for f, a_ in zip(R, a)]
        print("m%2d open %4d winners %3d (%4.1f%%) | AUC assets %.2f holders %.2f 6m change %.2f" % (m, len(R), sum(y), 100 * np.mean(y), auc(a, y), auc(h, y), auc(k, y)))
    for m in (12, 18, 24, 36):
        for x in (3e6, 5e6, 10e6, 15e6, 20e6, 25e6):
            r = replay(U, m, x, S)
            print("m%2d x%2d stop %3d of %3d | missed %3d of %3d winners (%.0f%%) | stopped right %.0f%% of never | fund-years saved %4.0f of %4.0f" %
                  (m, x / 1e6, r["stopped"], r["open"], r["missed"], r["winners"], 100 * r["missed"] / max(1, r["winners"]), 100 * r["right"] / max(1, r["never"]), r["saved"], r["spent"]))
