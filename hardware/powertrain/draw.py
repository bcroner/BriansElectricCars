#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Draw out/powertrain_views.png from interface.toml (needs matplotlib)."""
import json
import math
import os
import tomllib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "interface.toml"), "rb") as f:
    P = tomllib.load(f)
with open(os.path.join(HERE, "..", "bmis", "hardpoints.toml"), "rb") as f:
    W = tomllib.load(f)["clearance"]["wheel"]
BLUE, GREEN, RED, GREY = "#2f6db5", "#3b8f5a", "#c0392b", "#666666"
fig, axes = plt.subplots(2, 1, figsize=(11, 9.6), layout="constrained")


def rects(ax, zones, v, color, alpha, label):
    for k, z in enumerate(zones):
        ax.add_patch(Rectangle((z["min"][0], z["min"][v]), z["max"][0] - z["min"][0], z["max"][v] - z["min"][v],
                               fc=color, ec=color, alpha=alpha, label=label if k == 0 else None))


for ax, v, title in ((axes[0], 2, "Side view"), (axes[1], 1, "Top view")):
    rects(ax, P["engine_envelope"], v, BLUE, 0.35, "engine envelope")
    rects(ax, P["gearbox_envelope"], v, GREEN, 0.35, "gearbox envelope")
    rects(ax, P["engine_keepout"], v, RED, 0.45, "front drive and steering")
    pts = [m["point"] for m in P["mount"]]
    ax.scatter([p[0] for p in pts], [p[v] for p in pts], c="k", marker="s", s=45, zorder=5, label="mounts")
    ex = P["exhaust"]["flange_centers"]
    ax.scatter([p[0] for p in ex], [p[v] for p in ex], c="#e08a00", marker="D", s=45, zorder=5, label="exhaust joints")
    ax.set(title=title, xlabel="x, mm (rearward from the front axle)", ylabel=("z, mm above ground" if v == 2 else "y, mm (right side positive)"),
           xlim=(-900, 1250), aspect="equal")
    ax.grid(alpha=0.25)
x0, z0 = P["datum"]["point"][0], P["datum"]["point"][2]
s = math.tan(math.radians(P["datum"]["tilt_deg"]))
axes[0].plot([-470, 1150], [z0 + s * (x0 + 470), z0 - s * (1150 - x0)], "k-.", lw=1.2, label="crank axis")
axes[0].plot([-800, 470], [815, 985], color=GREY, lw=2, label="underside of hood inner")
axes[0].add_patch(Circle((0, W["front_center"][2]), W["tire_od_mm"] / 2, fill=False, ec=GREY, ls="--", label="front tire"))
axes[0].set_ylim(-20, 1060)
with open(os.path.join(HERE, "..", "bmis", "front_wheel_envelope.json")) as f:
    WHEEL = max(json.load(f)["slabs"], key=lambda s: -min(p[1] for p in s["outline"]))["outline"]
for k, side in enumerate((1, -1)):
    axes[1].add_patch(Polygon([(x, side * y) for x, y in WHEEL], fc="none", ec=GREY, ls="--",
                             label="BMIS wheel envelope (widest)" if k == 0 else None))
axes[1].set_ylim(620, -620)
for ax in axes:
    ax.axvline(x0, color="k", lw=0.8, ls=":")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=9)
fig.savefig(os.path.join(HERE, "out", "powertrain_views.png"), dpi=130)
