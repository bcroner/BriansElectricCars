#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Judge the lab's results for the head alloy: pass or fail, against what the head's analysis needs.

    python3 evaluate.py results.csv

results.csv columns: set,value,unbroken   one row per sample, for example
    A1,241.0,      yield strength, MPa
    B1,95,yes      staircase: stress amplitude, MPa, and whether it reached 10 million cycles
    B2,84.7,yes    held level, and whether it reached 100 million cycles
    C1,14200,      cycles to a 25 % load drop
    D1,186.5,      lowest conduction measured on that disc from 100 to 250 C, W/mK
"""
from __future__ import annotations

import csv
import math
import statistics
import sys

import samples


def k_factor(n: int, share: float, confidence: float) -> float:
    """One-sided tolerance factor for normal data."""
    from scipy.stats import nct, norm
    return float(nct.ppf(confidence, n - 1, norm.ppf(share) * math.sqrt(n)) / math.sqrt(n))


def lower_bound(values: list, share: float, confidence: float) -> float:
    return statistics.mean(values) - k_factor(len(values), share, confidence) * statistics.stdev(values)


def staircase(rows: list) -> tuple[float, float]:
    """Mean fatigue strength and its scatter, by maximum likelihood on pass or fail at each level."""
    from scipy.optimize import minimize
    from scipy.stats import norm
    x, ok = [r[0] for r in rows], [r[1] for r in rows]
    if len(set(ok)) < 2:
        raise ValueError("the staircase needs both broken and unbroken samples")

    def cost(p):
        m, s = p[0], abs(p[1]) + 1e-3
        return -sum(math.log(max(norm.sf((v - m) / s) if good else norm.cdf((v - m) / s), 1e-12)) for v, good in zip(x, ok))
    best = min((minimize(cost, (statistics.mean(x), s), method="Nelder-Mead") for s in (2.0, 5.0, 12.0)), key=lambda r: r.fun)
    # small staircases understate the scatter: never take less than 5 % of the mean
    return float(best.x[0]), max(abs(float(best.x[1])), 0.05 * float(best.x[0]))


def judge(c: dict, data: dict) -> list:
    """[(set, text, True, False or None when missing)]"""
    a, out = c["accept"], []
    for t in c["test"]:
        k, T = t["id"], t["temperature"]
        rows = data.get(k, [])
        if k in ("A5", "D2", "E1"):
            continue
        if len(rows) < t["count"]:
            out.append((k, f"{t['what']}: {len(rows)} of {t['count']} results", None))
            continue
        v = [r[0] for r in rows]
        if k[0] == "A":
            need, got = samples.needed(c, "yield", T), lower_bound(v, a["share"], a["confidence"])
            out.append((k, f"yield at {T} C, {t['direction']}: mean {statistics.mean(v):.0f}, lower bound {got:.0f}, needs {need:.0f} MPa", got >= need))
        elif k == "B1":
            m, s = staircase(rows)
            need = samples.needed(c, "fatigue", T)
            out.append((k, f"fatigue at {T} C, 10 million cycles: mean {m:.0f}, less two deviations {m - 2 * s:.0f}, needs {need:.0f} MPa", m - 2 * s >= need))
        elif k == "B2":
            need = a["fatigue_level_factor"] * samples.needed(c, "fatigue", T)
            out.append((k, f"100 million cycles at {min(v):.0f} MPa or more: {sum(r[1] for r in rows)} of {len(rows)} unbroken, needs {need:.0f} MPa and all", min(v) >= need - 0.5 and all(r[1] for r in rows)))
        elif k == "C1":
            out.append((k, f"strain cycling: worst {min(v):,.0f}, needs {a['strain_cycles_min']:,} cycles", min(v) >= a["strain_cycles_min"]))
        elif k == "D1":
            out.append((k, f"conduction: worst {min(v):.0f}, needs {a['conductivity_min']:.0f} W/mK", min(v) >= a["conductivity_min"]))
    return out


def read(path: str) -> dict:
    data: dict = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            data.setdefault(r["set"].strip(), []).append((float(r["value"]), (r.get("unbroken") or "").strip().lower() in ("yes", "y", "true", "1")))
    return data


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    res = judge(samples.load(), read(sys.argv[1]))
    for k, text, ok in res:
        print(f"{'MISSING' if ok is None else 'pass' if ok else 'FAIL':8}{k}  {text}")
    if any(ok is False for *_, ok in res):
        print("\nThe alloy does not meet the head's needs. Do not make a head from it.")
        return 1
    if any(ok is None for *_, ok in res):
        print("\nNot enough results to decide.")
        return 3
    print("\nThe alloy meets the head's needs on these tests. The passage blocks (E1) must pass too.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
