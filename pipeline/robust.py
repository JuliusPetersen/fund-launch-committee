"""Does the early-floor result survive a time holdout, other manager types, other start sizes and merger jumps?"""
import collections
import numpy as np
from robust_groups import kind
from analyse import data, at, reached, open_at, months_kept, replay, auc, H

D = data(); yms = D["months"]
U = [f for f in D["launches"] if f["seen"] >= H]
print(len(U), collections.Counter(map(kind, U)))


def line(name, L, S=100e6, rules=((12, .05), (12, .10), (12, .25), (24, .10), (24, .25))):
    out = []
    for m, q in rules:
        r = replay(L, m, q * S, S)
        out.append("m%d %2d%%: miss %d/%d right %d/%d yrs %d/%d" % (m, q * 100, r["missed"], r["winners"], r["right"], r["never"], r["saved"], r["spent"]))
    print("%-26s n=%d | %s" % (name, len(L), " | ".join(out)))


for S in (25e6, 50e6, 100e6, 200e6, 300e6):
    line("target %d" % (S / 1e6), U, S)
early = [f for f in U if f["start"] < "201701"]; late = [f for f in U if f["start"] >= "201701"]
for S in (50e6, 100e6):
    print("--", S / 1e6)
    line("launched 2012-2016", early, S); line("launched 2017-2021", late, S)
    for k in ("network", "platform", "boutique"):
        line(k, [f for f in U if kind(f) == k], S)
    for b in ("equity", "mixed", "bond", "flexible"):
        line(b, [f for f in U if f["bucket"] == b], S)
    line("start below 5m", [f for f in U if f["assets"][0] < 5e6], S)
    line("start 1m to 25m", [f for f in U if 1e6 <= f["assets"][0] < 25e6], S)
    line("peak in month 3 above 3m", [f for f in U if at(f, 3) >= 3e6], S)

print("\ncloser look at missed winners, target 100 floor 5 and target 50 floor 5")
for S, x in ((100e6, 5e6), (50e6, 5e6), (100e6, 10e6)):
    for f in U:
        if open_at(f, 12, S) and at(f, 12) < x and reached(f, S):
            t = next(i for i, a in enumerate(f["assets"]) if a >= S)
            j = max((f["assets"][i] - f["assets"][i - 1], i) for i in range(13, t + 1))
            print(int(S / 1e6), int(x / 1e6), f["id"], f["name"][:48], f["start"], "12m: %.1f" % (at(f, 12) / 1e6), "reached at", t, "largest month +%.0f at %d" % (j[0] / 1e6, j[1]), f["group"][:18])

print("\nstairs")
def stairs(L, S, steps):
    stop = {}
    for f in L:
        for m, x in steps:
            if open_at(f, m, S) and at(f, m) < x:
                stop[f["id"]] = m; break
    first = steps[0][0]
    R = [f for f in L if open_at(f, first, S)]
    miss = sum(f["id"] in stop and reached(f, S) for f in R); win = sum(reached(f, S) for f in R)
    sv = sum(months_kept(f, stop[f["id"]]) for f in R if f["id"] in stop and not reached(f, S)) / 12
    sp = sum(months_kept(f, first) for f in R if not reached(f, S)) / 12
    return "stopped %d of %d, missed %d/%d, years %d/%d" % (len(stop), len(R), miss, win, sv, sp)
for S in (50e6, 100e6):
    for st in ([(12, .05)], [(12, .05), (24, .10)], [(12, .05), (24, .10), (36, .20)], [(12, .05), (24, .15), (36, .25)], [(24, .10)], [(36, .10)], [(36, .25)], [(36, .5)]):
        for nm, L in (("all", U), ("early", early), ("late", late)):
            print(int(S / 1e6), st, nm, stairs(L, S, [(m, q * S) for m, q in st]))
