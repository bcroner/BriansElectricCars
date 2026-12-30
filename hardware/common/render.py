#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Render the systems' STEP files to PNG for the documents (needs cadquery and matplotlib)."""
import os

import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageChops
from matplotlib.colors import to_rgb
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HW = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
LIGHT = np.array([-0.4, -0.55, 0.73])


def mesh(path, tol):
    v, t = [], []
    for s in cq.importers.importStep(os.path.join(HW, path)).solids().vals():
        a, b = s.tessellate(tol, 0.5)
        n = len(v)
        v += [(p.x, p.y, p.z) for p in a]
        t += [(i + n, j + n, k + n) for i, j, k in b]
    return np.array(v)[np.array(t)]


def draw(out, layers, view, tol=3.0, size=(12, 6.4)):
    fig = plt.figure(figsize=size)
    ax = fig.add_axes([0, 0, 1, 1], projection="3d", proj_type="ortho")
    pts = []
    tris, cols = [], []
    for path, color, alpha in layers:
        T = mesh(path, tol)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        shade = 0.42 + 0.58 * np.abs(n @ LIGHT)
        c = np.clip(np.array(to_rgb(color)) * shade[:, None], 0, 1)
        tris.append(T); cols.append(np.c_[c, np.full(len(c), alpha)]); pts.append(T.reshape(-1, 3))
    # one collection, so the parts sort against each other by depth
    ax.add_collection3d(Poly3DCollection(np.concatenate(tris), facecolors=np.concatenate(cols), edgecolors="none"))
    p = np.concatenate(pts)
    lo, hi = p.min(0), p.max(0)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(hi - lo, zoom=1.0)
    ax.view_init(*view); ax.set_axis_off()
    path = os.path.join(HW, out)
    fig.savefig(path, dpi=150)
    im = Image.open(path).convert("RGB")
    box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    im.crop((box[0] - 15, box[1] - 15, box[2] + 15, box[3] + 15)).save(path)
    plt.close(fig)


if __name__ == "__main__":
    cell = ("safety_cell/out/safety_cell.step", "#5b7fa6", 1.0)
    v8 = ("engine_v8/out/open_v8.step", "#c8553d", 1.0)
    susp = ("suspension/out/open_suspension.step", "#3a3d42", 1.0)
    draw("safety_cell/out/safety_cell.png", [cell], (22, -125))
    draw("engine_v8/out/open_v8.png", [v8], (24, -128), 1.5)
    draw("suspension/out/open_suspension.png", [susp], (24, -125))
    draw("brakes/out/open_brakes.png", [("brakes/out/open_brakes.step", "#8d939c", 1.0)], (55, -80), 1.0)
    draw("gearbox/out/open_gearbox.png", [("gearbox/out/open_gearbox.step", "#b98a3e", 1.0)], (20, -120), 1.0)
    draw("safety_cell/out/chassis.png", [cell, v8, susp], (24, -125))
