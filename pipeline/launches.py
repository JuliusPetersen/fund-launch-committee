"""Select the active fund launches and write one compact row per launch.

Age 0 is the first month-end with assets above zero.
Left out: conversions, ETFs, index funds, money market funds, guaranteed funds and
funds with a fixed end date, because they are sold in a window and then run off.
"""
import json, pathlib, re, statistics, unicodedata

from panel import load, ROOT

DROP = ("GARANTIZ", "GARANT", "GESTION PASIVA", "REPLICA", "INDICE", "OBJETIVO CONCRETO", "MONETARIO")
DATED = re.compile(r"\b20[1-4]\d\b|\bHORIZONTE|\bVENCIMIENTO|\bOBJETIVO \d|\bGARANT|\bRENTAS? [IVX]+\b|\bCUPON|\bDEUDA PUBLICA ESPA|\bBUY ?& ?HOLD|\bPLAZO FIJO|\bCOMPROMISO|\b\d{1,2}[-/]20\d\d")
INDEXED = re.compile(r"\bINDICE|\bINDEX|\bETF\b|NASDAQ.?100|S&P ?500|\bIBEX|STOXX ?50\b|\bMSCI\b")
# Building blocks for a bank's own discretionary portfolios. The bank decides the inflow, nobody sells them.
CAPTIVE = re.compile(r"\bMASTER\b|\bCARTERAS?\b|\bSMART MONEY\b|\bGESTION DINAMICA\b|\bGESTION DISCRECIONAL")


def plain(s):
    return unicodedata.normalize("NFKD", s.replace("á", "a").upper()).encode("ascii", "ignore").decode()


def bucket(cat):
    c = plain(cat)
    if any(d in c for d in DROP):
        return None
    if "MIXTA" in c:
        return "mixed"
    if "RENTA VARIABLE" in c:
        return "equity"
    if "RENTA FIJA" in c:
        return "bond"
    if "RETORNO ABSOLUTO" in c or "GLOBAL" in c:
        return "flexible"
    return None


def select(yms, P):
    end = len(yms) - 1
    out, why = [], {}

    def skip(reason):
        why[reason] = why.get(reason, 0) + 1

    for (reg, comp), p in P.items():
        if p["first"] == 0 or not p["assets"]:
            continue
        if p["converted"]:
            skip("conversion of an existing fund"); continue
        if p["etf"].strip().upper().startswith("S"):
            skip("ETF"); continue
        cats = [c for c in p["cats"] if c[1]]
        if not cats:
            skip("closed before the first quarterly report or no category"); continue
        b = bucket(cats[0][1])
        if b is None:
            skip("guaranteed, index, target-return or money market"); continue
        if any("REPLICA" in plain(c[2]) for c in cats[:4]):
            skip("index fund"); continue
        label = plain(p["name"] + " " + (p["cname"] if comp != "0" else ""))
        if INDEXED.search(label):
            skip("index fund"); continue
        if CAPTIVE.search(label):
            skip("building block for in-house portfolios"); continue
        if DATED.search(label):
            skip("fixed end date"); continue
        t0 = min(p["assets"])
        if t0 < 1:
            continue
        last = max(p["assets"])
        n = last - t0 + 1
        A, H, G = [], [], []
        for t in range(t0, last + 1):
            A.append(p["assets"].get(t, 0.0)); H.append(p["holders"].get(t, 0.0)); G.append(p["growth"].get(t, 0.0))
        for i in range(1, n):  # carry forward single missing months
            if A[i] == 0:
                A[i], H[i] = A[i - 1], H[i - 1]
        gone = p["last"] < end or last < end - 2
        fees = [f for f in p["fees"] if f[0] >= t0]
        ter = statistics.median([f[1] * 4 for f in fees[:8]]) if fees else None
        out.append(dict(id=f"{reg}-{comp}", name=p["name"] + (" / " + p["cname"] if comp != "0" else ""), start=yms[t0], t0=t0,
                        bucket=b, category=cats[0][1], manager=p["manager"], group=p["group"], gone=gone, seen=end - t0,
                        ter=ter, assets=[round(a) for a in A], holders=[round(h) for h in H], growth=[round(g, 5) for g in G]))
    return out, why


if __name__ == "__main__":
    yms, P = load()
    L, why = select(yms, P)
    json.dump(dict(first=yms[0], last=yms[-1], months=yms, launches=L), open(ROOT / ".cache" / "launches.json", "w"))
    print(yms[0], yms[-1], len(yms), "months;", len(L), "active launches")
    for k, v in sorted(why.items(), key=lambda x: -x[1]):
        print("  left out", v, k)
