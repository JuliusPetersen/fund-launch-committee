"""Turn the cached CNMV zips into three compact CSV files per month.

reg   one row per living sub-fund: name, ETF flag, manager, group
mens  one row per share class: last reported NAV, holders and assets of the month
trim  (quarter ends only) investment category, structure and costs per share class
"""
import csv, io, pathlib, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
ZIPS, OUT = ROOT / ".cache" / "zips", ROOT / ".cache" / "months"


def text(node, tag):
    x = node.find(tag)
    return (x.text or "").strip() if x is not None and x.text else ""


def last_day(node, block):
    """Last day of the month with a value above zero. Returns (day, value)."""
    best = (0, "")
    box = node.find(block)
    if box is None:
        return best
    for x in box:
        day = int(re.search(r"(\d+)$", x.tag).group(1))
        if x.text and float(x.text) > 0 and day > best[0]:
            best = (day, x.text.strip())
    return best


def entities(z, prefix):
    names = [n for n in z.namelist() if n.upper().startswith(prefix) and n.upper().endswith(".XML")]
    if not names:
        return
    with z.open(names[0]) as f:
        for _, el in ET.iterparse(f):
            if el.tag == "Entidad":
                yield el
                el.clear()


def one(path):
    ym = path.stem
    target = OUT / f"{ym}.done"
    if target.exists():
        return ym, "cached"
    z = zipfile.ZipFile(path)
    rows = {"reg": [], "mens": [], "trim": []}
    for e in entities(z, "FONDREGISTRO"):
        for c in e.iter("Compartimento"):
            rows["reg"].append([ym, text(e, "NumeroRegistro"), text(c, "NumeroCompartimento"),
                                text(e, "Denominacion"), text(c, "DenominacionCompartimento"), text(e, "ETF"),
                                text(e, "Gestora/DenominacionGestora"), text(e, "Gestora/GrupoGestora/DenominacionGrupoGestora")])
    for e in entities(z, "FONDMENS"):
        for c in e.iter("Compartimento"):
            for k in c.iter("Clase"):
                nav, hol, pat = (last_day(k, b) for b in ("VLDiario", "ParticipesDiario", "PatrimonioDiario"))
                rows["mens"].append([ym, text(e, "NumeroRegistro"), text(c, "NumeroCompartimento"),
                                     text(k, "NumeroClase"), text(k, "ISIN"), nav[1], hol[1], pat[1], pat[0]])
    for e in entities(z, "FONDTRIM"):
        for c in e.iter("Compartimento"):
            for k in c.iter("Clase"):
                rows["trim"].append([ym, text(e, "NumeroRegistro"), text(c, "NumeroCompartimento"), text(k, "NumeroClase"),
                                     text(c, "VocacionInversora"), text(c, "ClaseFondo"), text(k, "Patrimonio"),
                                     text(k, "ComisionGestion"), text(k, "RatioTotalGastos/RatioTotalGastos_TrimestreActual")])
    for kind, data in rows.items():
        if data:
            with open(OUT / f"{kind}_{ym}.csv", "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(data)
    target.write_text("ok")
    return ym, {k: len(v) for k, v in rows.items()}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    good = []
    for p in sorted(ZIPS.glob("*.zip")):
        if zipfile.is_zipfile(p):
            good.append(p)
    with ProcessPoolExecutor(4) as ex:
        for ym, info in ex.map(one, good):
            if info != "cached":
                print(ym, info, flush=True)
