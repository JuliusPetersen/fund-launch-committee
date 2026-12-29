"""Write public/data/launches.json: every launch with a full 60 months of history, in small units."""
import json
import numpy as np
from robust_groups import kind
from analyse import data, at, open_at, reached, H, ROOT

BUCKETS = ["equity", "mixed", "bond", "flexible"]
KINDS = ["network", "platform", "boutique"]
TARGETS = (25e6, 50e6, 100e6)


def even_odds(U, m, S):
    """Assets at age m that gave even odds of reaching S by month 60, from a logistic curve on log assets."""
    R = [f for f in U if open_at(f, m, S)]
    x = np.log(np.maximum([at(f, m) for f in R], 5e4) / 1e6)
    y = np.array([reached(f, S) for f in R], float)
    mid, X, w = x.mean(), None, np.zeros(2)
    X = np.column_stack([np.ones(len(x)), x - mid])
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(X[:, 0] * w[0] + X[:, 1] * w[1], -30, 30)))
        v = p * (1 - p) + 1e-9
        g = np.array([np.sum(X[:, k] * (y - p)) for k in (0, 1)])
        h = np.array([[np.sum(X[:, a] * X[:, b] * v) for b in (0, 1)] for a in (0, 1)])
        w = w + np.linalg.solve(h, g)
    level = float(np.exp(mid - w[0] / w[1])) * 1e6
    return round(level / 1e6, 1) if level < S else None


def main():
    D = data()
    U = [f for f in D["launches"] if f["seen"] >= H]
    rows = []
    for f in U:
        left = len(f["assets"]) if len(f["assets"]) <= H or (f["gone"] and len(f["assets"]) == H + 1) else None
        rows.append(dict(i=f["id"], n=f["name"], s=f["start"][:4] + "-" + f["start"][4:],
                         b=BUCKETS.index(f["bucket"]), g=KINDS.index(kind(f)), x=int("DEUTSCHE" in f["group"]), a=[int(v // 1e4) for v in f["assets"][: H + 1]], h=f["holders"][: H + 1], d=left))
    ladder = {str(int(S / 1e6)): {str(m): even_odds(U, m, S) for m in range(3, 37)} for S in TARGETS}
    out = ROOT / "public" / "data" / "launches.json"
    out.parent.mkdir(exist_ok=True)
    json.dump(dict(first=D["first"], last=D["last"], seed=1, ladder=ladder, launches=rows), open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(rows), "launches", round(out.stat().st_size / 1e3), "kB"); print({s: {m: v for m, v in l.items() if int(m) % 6 == 0} for s, l in ladder.items()})


if __name__ == "__main__":
    main()
