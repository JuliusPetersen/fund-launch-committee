"""Every number the page and the deck quote, computed in one place: data/facts.json."""
import json, re
import numpy as np
from analyse import data, at, reached, open_at, months_kept, replay, auc, H, ROOT
from robust_groups import kind

S, M = 100e6, 12
D = data(); L = D["launches"]
U = [f for f in L if f["seen"] >= H]


def rising(L, steps, first=M, S=S):
    """Several reviews in a row, always measured on the launches that are open at the first birthday."""
    R = [f for f in L if open_at(f, first, S)]
    stop = {}
    for f in R:
        for m, q in steps:
            if open_at(f, m, S) and at(f, m) < q * S:
                stop[f["id"]] = m
                break
    out = [f for f in R if f["id"] in stop]
    return dict(open=len(R), stopped=len(out), missed=sum(reached(f, S) for f in out), successes=sum(reached(f, S) for f in R),
                saved=round(sum(months_kept(f, stop[f["id"]]) for f in out if not reached(f, S)) / 12),
                spent=round(sum(months_kept(f, first) for f in R if not reached(f, S)) / 12))


def date_test(L, m, bar=None):
    """One review at month m. Without a bar it takes the highest one, in steps of EUR 0.5m, that stops at most one later success."""
    if bar is None:
        wins = sorted(at(f, m) for f in L if open_at(f, m, S) and reached(f, S))
        bar = wins[1] // 5e5 * 5e5
    return bar, rising(L, [(m, bar / S)], first=min(M, m))


def three_steps(L):
    """The three bars, on a EUR 0.5m grid, that save the most on these launches and stop at most one later success."""
    R = [f for f in L if open_at(f, M, S)]
    hit = np.array([reached(f, S) for f in R])
    size, kept = [], []
    for m in (12, 24, 36):
        size.append(np.array([at(f, m) if open_at(f, m, S) else np.inf for f in R]))
        kept.append(np.array([months_kept(f, m) for f in R]))
    cap = [int(date_test(L, m)[0] / 5e5) for m in (12, 24, 36)]
    best = (-1, None)
    for a in range(1, cap[0] + 1):
        s1 = size[0] < a * 5e5
        for b in range(a, cap[1] + 1):
            s2 = ~s1 & (size[1] < b * 5e5)
            if (hit & (s1 | s2)).sum() > 1:
                break
            for d in range(b, cap[2] + 1):
                s3 = ~s1 & ~s2 & (size[2] < d * 5e5)
                if (hit & (s1 | s2 | s3)).sum() > 1:
                    break
                saved = (kept[0] * s1 + kept[1] * s2 + kept[2] * s3)[~hit].sum()
                best = max(best, (int(saved), (a / 200, b / 200, d / 200)))
    return best[1]


def wilson(r, z=1.96):
    """Upper end of the 95% interval for the share of later successes that the rule stops."""
    n, p = r["winners"], r["missed"] / r["winners"]
    return (p + z * z / (2 * n) + z * (p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / (1 + z * z / n)


def short(r):
    return {k: (round(v) if isinstance(v, float) else v) for k, v in r.items()}


early = [f for f in U if f["start"] < "201701"]; late = [f for f in U if f["start"] >= "201701"]
floor = date_test(early, M)[0] / S * 100
later = [f for f in U if open_at(f, M, S) and reached(f, S)]
jump = []
for f in later:
    t = next(i for i, a in enumerate(f["assets"]) if a >= S)
    if f["assets"][t] >= 1.5 * f["assets"][t - 1]:
        jump.append(f["id"])
low = next(f for f in later if at(f, M) < 5e6)
F = dict(
    first_month=D["first"], last_month=D["last"], months=len(D["months"]), launches_all=len(L), launches=len(U),
    alive_60=sum(len(f["assets"]) > H for f in U), ever=sum(reached(f, S) for f in U), by_12=sum(reached(f, S, M) for f in U),
    gone_12=sum(len(f["assets"]) <= M and not reached(f, S) for f in U),
    floors={str(q): short(replay(U, M, q / 100 * S, S)) for q in (5, 10, 15, 20, 25)},
    targets={str(int(t / 1e6)): short(replay(U, M, .05 * t, t)) for t in (25e6, 50e6, 100e6, 200e6)},
    holdout=dict(chosen=f"{floor:g}", early=short(replay(early, M, floor / 100 * S, S)), late=short(replay(late, M, floor / 100 * S, S)),
                 early5=short(replay(early, M, .05 * S, S)), late5=short(replay(late, M, .05 * S, S))),
    kinds={k: {q: short(replay([f for f in U if kind(f) == k], M, int(q) / 100 * S, S)) for q in ("5", "10", "25")} for k in ("network", "platform", "boutique")},
    types={b: short(replay([f for f in U if f["bucket"] == b], M, .05 * S, S)) for b in ("equity", "mixed", "bond", "flexible")},
    rules={"one_low": rising(U, [(12, .05)]), "rising": rising(U, [(12, .05), (24, .10), (36, .20)]),
           "one_nine": rising(U, [(12, .09)]), "year3_all": rising(U, [(36, 1)]), "soft": rising(U, [(12, .05), (24, .09), (36, .11)])},
    one_low_late=rising(late, [(12, .05)]),
    dates={}, start_6=f"{sorted(at(f, 6) for f in U if open_at(f, 6, S) and reached(f, S))[1] / 1e6:.1g}",
    after_60={k: sum(any(a >= S for a in f["assets"]) for f in U if open_at(f, M, S) and not reached(f, S) and at(f, M) < x) for k, x in (("all", S), ("low", 5e6))},
    signal={k: round(auc([at(f, M, k) for f in U if open_at(f, M, S)], [reached(f, S) for f in U if open_at(f, M, S)]), 2) for k in ("assets", "holders")},
    upper=round(100 * wilson(replay(U, M, .05 * S, S))), big_jump=len(jump), exception=dict(id=low["id"], start=low["start"], at12=round(at(low, M) / 1e6, 1), reached=next(i for i, a in enumerate(low["assets"]) if a >= S)),
    house=sum(bool(re.search(r"DEUTSCHE|DWS", f["group"] + f["name"])) for f in U),
)
R = [f for f in U if open_at(f, M, S)]
F["bands"] = [dict(lo=lo, hi=hi, n=len(b), hits=sum(reached(f, S) for f in b))
              for lo, hi in ((0, 5), (5, 10), (10, 25), (25, 50), (50, 100)) for b in [[f for f in R if lo * 1e6 <= at(f, M) < hi * 1e6]]]
for m in (9, 12, 15, 18, 24, 36):
    bar, r = date_test(U, m)
    old, _ = date_test(early, m)
    new = date_test(late, m, old)[1]
    F["dates"][str(m)] = dict(bar=f"{bar / 1e6:g}", missed=r["missed"], saved=r["saved"], old_bar=f"{old / 1e6:g}", late_missed=new["missed"], late_saved=new["saved"])
(ROOT / "data").mkdir(exist_ok=True)
old_steps = three_steps(early)
F["steps_old"] = dict(bars=[f"{q * 100:g}" for q in old_steps], late=rising(late, list(zip((12, 24, 36), old_steps))))
json.dump(F, open(ROOT / "data" / "facts.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(F, ensure_ascii=False))
