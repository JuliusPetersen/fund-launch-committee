"""Shared helpers and the main analysis on the active launches.

Outcome: the fund reached the target size at any month-end up to age 60 months.
Rule: at review month m, stop every open launch that has not reached the target and holds less than x.
"""
import json, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
H = 60


def data():
    return json.load(open(ROOT / ".cache" / "launches.json"))


def at(f, m, key="assets"):
    x = f[key]
    return x[m] if m < len(x) else 0.0


def reached(f, S, upto=H):
    return max(f["assets"][: upto + 1]) >= S


def open_at(f, m, S):
    """Alive at month m and still below the target until then."""
    return len(f["assets"]) > m and not reached(f, S, m)


def months_kept(f, m):
    """Months the fund went on after the review, up to age 60."""
    return max(0, min(len(f["assets"]) - 1, H) - m)


def replay(L, m, x, S, key="assets"):
    R = [f for f in L if open_at(f, m, S)]
    stop = [f for f in R if at(f, m, key) < x]
    win = [f for f in R if reached(f, S)]
    miss = [f for f in stop if reached(f, S)]
    never = [f for f in R if not reached(f, S)]
    right = [f for f in stop if not reached(f, S)]
    return dict(open=len(R), stopped=len(stop), winners=len(win), missed=len(miss), never=len(never), right=len(right),
                saved=sum(months_kept(f, m) for f in right) / 12, spent=sum(months_kept(f, m) for f in never) / 12)


def auc(score, y):
    s, y = np.asarray(score, float), np.asarray(y, bool)
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = s.argsort(kind="mergesort")
    r = np.empty(len(s)); r[order] = np.arange(1, len(s) + 1)
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    r = (np.bincount(inv, r) / cnt)[inv]
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
