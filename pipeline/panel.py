"""Build one record per fund launch from the monthly CSV files.

A product is a sub-fund (register number + compartment number).
A launch is a product that enters the register after January 2012 and whose
share classes did not exist before under another product (that would be a conversion).
"""
import collections, csv, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ROOT / ".cache" / "months"


def rows(kind, ym):
    p = MONTHS / f"{kind}_{ym}.csv"
    if not p.exists():
        return []
    return list(csv.reader(open(p, encoding="utf-8")))


def num(x):
    return float(x) if x else 0.0


def load():
    yms = sorted(p.stem for p in MONTHS.glob("*.done"))
    P = {}
    isin_home, prev_nav, prev_pat = {}, {}, {}
    for t, ym in enumerate(yms):
        for _, reg, comp, name, cname, etf, manager, group in rows("reg", ym):
            p = P.setdefault((reg, comp), dict(first=t, last=t, name=name, cname=cname, etf=etf, manager=manager,
                                               group=group, assets={}, holders={}, growth={}, cats=[], fees=[], converted=False))
            p["last"], p["name_last"] = t, name
        nav_now, pat_now = {}, {}
        agg = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
        for _, reg, comp, cl, isin, nav, hol, pat, day in rows("mens", ym):
            k = (reg, comp)
            if k not in P:
                continue
            if isin:
                home = isin_home.setdefault(isin, k)
                if home != k and P[k]["first"] >= t - 1:
                    P[k]["converted"] = True
            c = (reg, comp, cl)
            nav, pat = num(nav), num(pat)
            a = agg[k]
            a[0] += pat
            a[1] += num(hol)
            if nav > 0 and pat > 0:
                nav_now[c], pat_now[c] = nav, pat
                if c in prev_nav:
                    r = nav / prev_nav[c] - 1
                    if abs(r) < 0.6:
                        a[2] += prev_pat[c] * r
                        a[3] += prev_pat[c]
        for k, (pat, hol, gain, base) in agg.items():
            if pat > 0:
                P[k]["assets"][t] = pat
                P[k]["holders"][t] = hol
                P[k]["growth"][t] = gain / base if base else 0.0
        prev_nav, prev_pat = nav_now, pat_now
        for _, reg, comp, cl, cat, struct, pat, fee, ter in rows("trim", ym):
            k = (reg, comp)
            if k in P and len(P[k]["cats"]) < 40:
                P[k]["cats"].append((t, cat, struct))
                if ter and num(pat) > 0:
                    P[k]["fees"].append((t, num(ter), num(pat)))
    return yms, P


if __name__ == "__main__":
    yms, P = load()
    print(len(yms), yms[0], yms[-1], "products", len(P))
    L = {k: p for k, p in P.items() if p["first"] > 0 and p["assets"]}
    print("entered later:", len(L), "converted:", sum(p["converted"] for p in L.values()))
    cats = collections.Counter(p["cats"][0][1] if p["cats"] else "none" for p in L.values() if not p["converted"])
    for c, n in cats.most_common():
        print(n, c)
