"""Every number the page and the deck quote, computed in one place: data/facts.json."""
import json, re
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


def wilson(r, z=1.96):
    """Upper end of the 95% interval for the share of later successes that the rule stops."""
    n, p = r["winners"], r["missed"] / r["winners"]
    return (p + z * z / (2 * n) + z * (p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / (1 + z * z / n)


def short(r):
    return {k: (round(v) if isinstance(v, float) else v) for k, v in r.items()}


early = [f for f in U if f["start"] < "201701"]; late = [f for f in U if f["start"] >= "201701"]
floor = max(q for q in range(1, 51) if replay(early, M, q / 100 * S, S)["missed"] <= 1)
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
    holdout=dict(chosen=floor, early=short(replay(early, M, floor / 100 * S, S)), late=short(replay(late, M, floor / 100 * S, S)),
                 early5=short(replay(early, M, .05 * S, S)), late5=short(replay(late, M, .05 * S, S))),
    kinds={k: {q: short(replay([f for f in U if kind(f) == k], M, int(q) / 100 * S, S)) for q in ("5", "10", "25")} for k in ("network", "platform", "boutique")},
    types={b: short(replay([f for f in U if f["bucket"] == b], M, .05 * S, S)) for b in ("equity", "mixed", "bond", "flexible")},
    rules={"one_low": rising(U, [(12, .05)]), "two": rising(U, [(12, .05), (24, .10)]), "rising": rising(U, [(12, .05), (24, .10), (36, .20)]),
           "year2": rising(U, [(24, .10)]), "year3_low": rising(U, [(36, .10)]), "year3": rising(U, [(36, .25)])},
    rules_late={"rising": rising(late, [(12, .05), (24, .10), (36, .20)]), "year3": rising(late, [(36, .25)])},
    signal={k: round(auc([at(f, M, k) for f in U if open_at(f, M, S)], [reached(f, S) for f in U if open_at(f, M, S)]), 2) for k in ("assets", "holders")},
    upper=round(100 * wilson(replay(U, M, .05 * S, S))), big_jump=len(jump), exception=dict(id=low["id"], name=low["name"], start=low["start"], at12=round(at(low, M) / 1e6, 1), reached=next(i for i, a in enumerate(low["assets"]) if a >= S)),
    house=[f["name"] for f in U if re.search(r"DEUTSCHE|DWS", f["group"] + f["name"])],
)
R = [f for f in U if open_at(f, M, S)]
F["bands"] = [dict(lo=lo, hi=hi, n=len(b), hits=sum(reached(f, S) for f in b))
              for lo, hi in ((0, 5), (5, 10), (10, 25), (25, 50), (50, 100)) for b in [[f for f in R if lo * 1e6 <= at(f, M) < hi * 1e6]]]
F["steps"] = {k: F["rules"]["rising"][k] - F["rules"]["one_low"][k] for k in ("missed", "saved")}
(ROOT / "data").mkdir(exist_ok=True)
json.dump(F, open(ROOT / "data" / "facts.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(F, ensure_ascii=False))
