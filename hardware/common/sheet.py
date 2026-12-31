# SPDX-License-Identifier: AGPL-3.0-or-later
"""Engineering drawing sheets from CadQuery solids: views with hidden lines, sections,
dimensions, notes and a title block. All sizes on the sheet are mm; A3 landscape."""
from __future__ import annotations

import math
from fractions import Fraction

import cadquery as cq
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

W, H = 420.0, 297.0
THICK, THIN = 0.9, 0.35
plt.rcParams["pdf.fonttype"] = 3
plt.rcParams["hatch.linewidth"] = 0.25


def _polylines(shape, tol: float) -> list:
    out = []
    if shape is None or shape.IsNull():
        return out
    for e in cq.Shape.cast(shape).Edges():
        n = 2 if e.geomType() == "LINE" else max(8, min(120, int(e.Length() / tol)))
        out.append([(p.x, p.y) for p in e.positions([i / (n - 1) for i in range(n)])])
    return out


def project(solid, direction, right, tol: float = 0.8) -> tuple[list, list]:
    """Visible and hidden edges seen from `direction` (points at the viewer), `right` to the right."""
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
    from OCP.BRepLib import BRepLib
    h = HLRBRep_Algo()
    h.Add(solid.wrapped)
    h.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*direction), gp_Dir(*right))))
    h.Update(); h.Hide()
    s = HLRBRep_HLRToShape(h)
    vis, hid = [], []
    for fn, to in ((s.VCompound, vis), (s.OutLineVCompound, vis), (s.HCompound, hid), (s.OutLineHCompound, hid)):
        q = fn()
        if q is not None and not q.IsNull():
            BRepLib.BuildCurves3d_s(q)
            to += _polylines(q, tol)
    return vis, hid


def cut_faces(solid, origin, normal, right, tol: float = 0.4) -> list:
    """Loops of the solid's section by a plane: [(outer, [holes])], in the plane's coordinates."""
    pl = cq.Plane(origin=origin, xDir=right, normal=normal)
    face = cq.Face.makePlane(2000, 2000, pl.origin, pl.zDir)
    got = []
    for f in solid.intersect(face).Faces():
        def loop(w):
            pts = []
            for e in w.Edges() if len(w.Edges()) == 1 else cq.Workplane(obj=w).wires().val().Edges():
                n = 2 if e.geomType() == "LINE" else max(8, min(160, int(e.Length() / tol)))
                p = [pl.toLocalCoords(v) for v in e.positions([i / (n - 1) for i in range(n)])]
                pts.append([(v.x, v.y) for v in p])
            chain = pts.pop(0)
            while pts:                                        # order the edges head to tail
                end = chain[-1]
                k = min(range(len(pts)), key=lambda i: min(math.dist(end, pts[i][0]), math.dist(end, pts[i][-1])))
                q = pts.pop(k)
                chain += q if math.dist(end, q[0]) <= math.dist(end, q[-1]) else q[::-1]
            return chain
        got.append((loop(f.outerWire()), [loop(w) for w in f.innerWires()]))
    return got


class Sheet:
    def __init__(self, number: str, title: str, material: str, finish: str, scale: float, qty: str = "1", mass: float | None = None, issue: str = "A", project_name: str = "Open V8 single-cylinder test engine"):
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        a = self.ax = self.fig.add_axes([0, 0, 1, 1])
        a.set_xlim(0, W); a.set_ylim(0, H); a.set_axis_off()
        self.s, self.number = scale, number
        a.add_patch(Rectangle((8, 8), W - 16, H - 16, fill=False, lw=THICK))
        x0, w, y1 = W - 8 - 190, 190, 60
        a.add_patch(Rectangle((x0, 8), w, y1 - 8, fc="white", ec="k", lw=THICK, zorder=5))
        rows = [("Title", title, x0, 48, 130), ("Drawing", f"{number}   issue {issue}", x0 + 130, 48, 60),
                ("Material", material, x0, 36, 130), ("Quantity", qty, x0 + 130, 36, 25), ("Scale", (lambda f: "none" if not scale else f"{scale:g}:1" if scale >= 1 else f"{f.numerator}:{f.denominator}")(Fraction(scale).limit_denominator(20)), x0 + 155, 36, 35),
                ("Treatment and finish", finish, x0, 24, 130), ("Mass", f"{mass:.3g} kg" if mass else "", x0 + 130, 24, 25), ("Units", "mm", x0 + 155, 24, 35)]
        for k, v, x, y, ww in rows:
            a.add_patch(Rectangle((x, y), ww, 12, fill=False, lw=THIN, zorder=6))
            a.text(x + 1.5, y + 9.2, k, fontsize=5, va="center", color="#555555", zorder=7)
            a.text(x + 1.5, y + 4, v, fontsize=7.2 if len(v) < 62 else 5.6, va="center", zorder=7)
        a.text(x0 + 1.5, 19.5, f"{project_name}. BriansElectricCars project, AGPL-3.0-or-later.", fontsize=5.6, va="center", zorder=7)
        a.text(x0 + 1.5, 15.7, "Unless stated: ISO 2768-mK, Ra 3.2, edges broken 0.2 to 0.4. First-angle views. Do not scale.", fontsize=5.6, va="center", zorder=7)
        a.text(x0 + 1.5, 11.5, "FOR REVIEW. Not checked or approved for manufacture. Checked:                       Approved:", fontsize=6.2, va="center", weight="bold", color="#a02020", zorder=7)

    # -- geometry. Views sit at a sheet position `at`, which is where the model's origin lands.
    def view(self, solid, at, direction, right, hidden: bool = True, label: str | None = None, scale: float | None = None, drop: float = 5):
        s = scale or self.s
        vis, hid = project(solid.val() if hasattr(solid, "val") else solid, direction, right)
        for group, st in ((hid if hidden else [], dict(lw=THIN, ls=(0, (6, 3)), color="#777777")), (vis, dict(lw=THICK, color="k"))):
            for p in group:
                self.ax.plot([at[0] + s * x for x, _ in p], [at[1] + s * y for _, y in p], solid_capstyle="round", **st)
        if label:
            self.label(label, at, vis, s, drop)

    def section(self, solid, at, origin, normal, right, label: str | None = None, scale: float | None = None, behind: bool = True, drop: float = 5):
        """Cut faces hatched; what lies behind the cut is drawn in thin lines."""
        s = scale or self.s
        allp = []
        if behind:
            pl = cq.Plane(origin=origin, xDir=right, normal=normal)
            half = cq.Workplane(pl).rect(2000, 2000).extrude(-2000).val()
            vis, _ = project(solid.intersect(half).translate(cq.Vector(*[-v for v in origin])), normal, right)
            for p in vis:
                self.ax.plot([at[0] + s * x for x, _ in p], [at[1] + s * y for _, y in p], lw=THIN * 1.3, color="#333333")
            allp += vis
        for outer, holes in cut_faces(solid, origin, normal, right):
            from matplotlib.path import Path
            from matplotlib.patches import PathPatch
            v, c = [], []
            for k, ring in enumerate([outer] + holes):
                turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) > 0
                ring = ring if turn == (k == 0) else ring[::-1]        # holes run the other way round
                r = [(at[0] + s * x, at[1] + s * y) for x, y in ring]
                v += r + [r[0]]
                c += [Path.MOVETO] + [Path.LINETO] * (len(r) - 1) + [Path.CLOSEPOLY]
            self.ax.add_patch(PathPatch(Path(v, c), fc="#eef1f5", ec="k", lw=THICK, hatch="////", zorder=2))
            allp.append(outer)
        if label:
            self.label(label, at, allp, s, drop)

    def label(self, text, at, lines, s, drop=5):
        xs = [x for p in lines for x, _ in p]; ys = [y for p in lines for _, y in p]
        self.ax.text(at[0] + s * (min(xs) + max(xs)) / 2, at[1] + s * min(ys) - drop, text, ha="center", va="top", fontsize=7.5, weight="bold", zorder=8)

    def center(self, a, b):
        self.ax.plot([a[0], b[0]], [a[1], b[1]], lw=THIN, color="#444444", ls=(0, (12, 2, 2, 2)), zorder=3)

    # -- dimensions, in sheet mm
    def _arrow(self, a, b):
        self.ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.14", lw=THIN, color="k", shrinkA=0, shrinkB=0), zorder=9)

    def dim(self, p, q, off, text, along: str | None = None, size: float = 6.8):
        """Dimension from p to q. along 'x' or 'y' measures one direction; off is the line's position on the sheet."""
        along = along or ("x" if abs(p[0] - q[0]) > abs(p[1] - q[1]) else "y")
        if along == "x":
            a, b, sgn = (p[0], off), (q[0], off), 1 if off > (p[1] + q[1]) / 2 else -1
            for r in (p, q):
                self.ax.plot([r[0], r[0]], [r[1] + sgn, off + sgn * 1.2], lw=THIN, color="k", zorder=8)
        else:
            a, b, sgn = (off, p[1]), (off, q[1]), 1 if off > (p[0] + q[0]) / 2 else -1
            for r in (p, q):
                self.ax.plot([r[0] + sgn, off + sgn * 1.2], [r[1], r[1]], lw=THIN, color="k", zorder=8)
        L = math.dist(a, b)
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if L > 9:
            self._arrow(m, a); self._arrow(m, b)
        else:                                                 # too short: arrows from outside
            u = ((b[0] - a[0]) / max(L, 1e-9), (b[1] - a[1]) / max(L, 1e-9))
            self._arrow((a[0] - 6 * u[0], a[1] - 6 * u[1]), a); self._arrow((b[0] + 6 * u[0], b[1] + 6 * u[1]), b)
        box = dict(fc="white", ec="none", pad=0.6)
        if along == "x":
            self.ax.text(m[0], m[1] + 0.3, text, ha="center", va="center" if L > len(text) * 1.5 else "bottom", fontsize=size, bbox=box, zorder=10)
        else:
            self.ax.text(m[0], m[1], text, ha="center", va="center", rotation=90, fontsize=size, bbox=box, zorder=10)

    def note(self, tip, at, text, size: float = 6.8, ha: str | None = None):
        ha = ha or ("left" if at[0] >= tip[0] else "right")
        self._arrow(at, tip)
        self.ax.text(at[0] + (0.8 if ha == "left" else -0.8), at[1], text, ha=ha, va="center", fontsize=size, bbox=dict(fc="white", ec="none", pad=0.5), zorder=10)

    def frame(self, at, *cells, tip=None):
        """Geometric tolerance frame, for example frame(at, 'position', '0.05', 'A')."""
        x = at[0]
        if tip:
            self._arrow((at[0], at[1] + 2.5), tip)
        for i, c in enumerate(cells):
            t = c
            w = 6 if len(t) < 3 else 1.45 * len(t) + 3.5
            self.ax.add_patch(Rectangle((x, at[1]), w, 5, fc="white", ec="k", lw=THIN, zorder=10))
            self.ax.text(x + w / 2, at[1] + 2.4, t, ha="center", va="center", fontsize=6.3, zorder=11)
            x += w

    def datum(self, tip, at, letter):
        self._arrow(at, tip)
        self.ax.text(at[0], at[1], letter, ha="center", va="center", fontsize=7, weight="bold", bbox=dict(fc="white", ec="k", lw=THIN, pad=1.6), zorder=11)

    def notes(self, at, lines, width_pt: float = 6.6, title: str = "Notes"):
        self.ax.text(at[0], at[1], title, fontsize=7.6, weight="bold", va="top")
        y = at[1] - 5
        i = 0
        for t in lines:
            more = t.startswith("   ")                        # carries on the note above
            t, i = t.strip(), i + (not more)
            self.ax.text(at[0], y, "" if more else f"{i}", fontsize=width_pt, va="top"); self.ax.text(at[0] + 5, y, t, fontsize=width_pt, va="top", linespacing=1.25)
            y -= 3.45 * (t.count("\n") + 1) + 0.9

    def save(self, pdf):
        pdf.savefig(self.fig)
        plt.close(self.fig)
