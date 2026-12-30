#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Manufacturing cost of a base, from base_costs.toml.

    python3 cost_model.py            # print the tables
    python3 cost_model.py --write    # refresh them in docs/cost-breakdown.md
    python3 cost_model.py --check    # fail if the document is out of date
"""
from __future__ import annotations

import argparse
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.join(HERE, "..", "docs", "cost-breakdown.md")
BEGIN, END = "<!-- cost tables: written by cost/cost_model.py -->", "<!-- end of cost tables -->"
LOW, MID, HIGH = range(3)
VOLUMES = (100, 250, 500, 1000, 3000)


def load() -> dict:
    with open(os.path.join(HERE, "base_costs.toml"), "rb") as f:
        return tomllib.load(f)


def unit_cost(c: dict, case: int, volume: float) -> dict[str, float]:
    """Cost of one base at a yearly volume, in dollars."""
    scale = (volume / c["reference_volume"]) ** c["parts_volume_exponent"]
    parts = sum(p["cost"][case] for p in c["part"]) * scale
    out = {"parts": parts,
           "freight and scrap": parts * c["freight_and_scrap"][case],
           "labour": c["labour"]["hours"][case] * c["labour"]["rate_usd_h"][case],
           "plant": c["plant"]["usd_per_year"][case] / volume}
    out["to build"] = sum(out.values())
    out["one-off share"] = sum(o["cost"][case] for o in c["one_off"]) / (volume * c["program_years"])
    out["with one-off"] = out["to build"] + out["one-off share"]
    return out


def break_even(c: dict, case: int, key: str) -> float | None:
    """Smallest yearly volume at which the cost meets the target (None above 10,000)."""
    if unit_cost(c, case, 1e4)[key] > c["target_usd"]:
        return None
    lo, hi = 1.0, 1e4
    for _ in range(60):
        mid = (lo * hi) ** 0.5
        lo, hi = (lo, mid) if unit_cost(c, case, mid)[key] <= c["target_usd"] else (mid, hi)
    return hi


def usd(x: float) -> str:
    return f"${round(x, -2):,.0f}"


def tables(c: dict) -> str:
    v = c["reference_volume"]
    u = [unit_cost(c, k, v) for k in range(3)]
    out = [f"### One base at {v} a year", "", "| | low | mid | high | basis |", "|---|---:|---:|---:|---|"]
    for g in dict.fromkeys(p["group"] for p in c["part"]):
        rows = [p for p in c["part"] if p["group"] == g]
        out.append(f"| **{g}** | " + " | ".join(f"**{usd(sum(p['cost'][k] for p in rows))}**" for k in range(3)) + " | |")
        out += [f"| {p['name']} | " + " | ".join(usd(x) for x in p["cost"]) + f" | {p['basis']} |" for p in rows]
    for key, label in (("parts", "**All parts**"), ("freight and scrap", "Inbound freight and scrap"),
                       ("labour", "Build labour"), ("plant", "Plant cost per base"), ("to build", "**Cost to build one base**")):
        out.append(f"| {label} | " + " | ".join(usd(x[key]) for x in u) + " | |")
    out += ["", "### Spent once, before the first sale", "", "| | low | mid | high |", "|---|---:|---:|---:|"]
    out += [f"| {o['name']} | " + " | ".join(f"${x/1e6:,.0f}M" for x in o["cost"]) + " |" for o in c["one_off"]]
    out.append("| **Total** | " + " | ".join(f"**${sum(o['cost'][k] for o in c['one_off'])/1e6:,.0f}M**" for k in range(3)) + " |")
    out += ["", f"### How volume changes the mid case (one-off costs spread over {c['program_years']} years)", "",
            "| bases a year | cost to build one | one-off share | both |", "|---:|---:|---:|---:|"]
    for n in VOLUMES:
        x = unit_cost(c, MID, n)
        out.append(f"| {n:,} | {usd(x['to build'])} | {usd(x['one-off share'])} | {usd(x['with one-off'])} |")
    out += ["", f"### Yearly volume needed to meet {usd(c['target_usd'])}", "", "| | low | mid | high |", "|---|---:|---:|---:|"]
    for key, label in (("to build", "building cost only"), ("with one-off", "one-off costs included")):
        vals = [break_even(c, k, key) for k in range(3)]
        out.append(f"| {label} | " + " | ".join("over 10,000" if x is None else f"about {float(f'{x:.2g}'):,.0f}" for x in vals) + " |")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    t = tables(load())
    if not (a.write or a.check):
        print(t)
        return 0
    with open(DOC, encoding="utf-8") as f:
        doc = f.read()
    head, rest = doc.split(BEGIN)
    new = f"{head}{BEGIN}\n\n{t}\n\n{END}{rest.split(END)[1]}"
    if a.check:
        if new != doc:
            print("docs/cost-breakdown.md is out of date: run python3 cost/cost_model.py --write")
        return int(new != doc)
    with open(DOC, "w", encoding="utf-8") as f:
        f.write(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
