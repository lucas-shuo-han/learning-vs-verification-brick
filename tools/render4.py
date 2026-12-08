"""Frozen V3 renderer (ai_review9 section 5.2): one structure per image, 2x2 grid of four fixed views
(front-oblique, back-oblique, side, top), 512 px per view -> 1024x1024 composite, fixed 0..20 axes, crisp brick edges.

Bricks are never dropped silently: render4() returns a status dict that counts every brick pattern found,
how many were drawn, and why any were not (unsupported dims / out of grid). Overlapping bricks are drawn
(later brick colour wins) and counted.
"""
from __future__ import annotations

import re

G = 20
LINE = re.compile(r"(\d+)x(\d+) \((\d+),(\d+),(\d+)\)")
DIMS = {(2, 4), (4, 2), (2, 6), (6, 2), (1, 2), (2, 1), (1, 4), (4, 1), (1, 6), (6, 1), (1, 8), (8, 1), (1, 1), (2, 2)}
VIEWS = (("front-oblique", 25, -60), ("back-oblique", 25, 120), ("side", 5, 0), ("top", 89, -90))


def lenient_bricks(text: str):
    st = {"n_patterns": 0, "drawn": 0, "bad_dims": 0, "out_of_grid": 0, "overlap_cells": 0, "non_brick_lines": 0}
    out = []
    for line in (l.strip() for l in (text or "").splitlines() if l.strip()):
        ms = list(LINE.finditer(line))
        if not ms:
            st["non_brick_lines"] += 1
            continue
        for m in ms:
            st["n_patterns"] += 1
            h, w, x, y, z = map(int, m.groups())
            if (h, w) not in DIMS:
                st["bad_dims"] += 1; continue
            if not (x >= 0 and y >= 0 and x + h <= G and y + w <= G and 0 <= z < G):
                st["out_of_grid"] += 1; continue
            out.append((h, w, x, y, z))
    return out, st


def render4(text: str, path) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    bricks, st = lenient_bricks(text)
    v = np.zeros((G, G, G), bool); c = np.zeros((G, G, G, 4)); cm = plt.get_cmap("tab20")
    for k, (h, w, x, y, z) in enumerate(bricks):
        st["overlap_cells"] += int(v[x:x + h, y:y + w, z].sum())
        v[x:x + h, y:y + w, z] = True; c[x:x + h, y:y + w, z] = cm(k % 20)
    st["drawn"] = len(bricks)
    fig = plt.figure(figsize=(8, 8))  # 8 in x 128 dpi = 1024 px; each view 512 px
    for i, (_, el, az) in enumerate(VIEWS):
        ax = fig.add_subplot(2, 2, i + 1, projection="3d")
        if v.any():
            ax.voxels(v, facecolors=c, edgecolor=(0, 0, 0, .6), linewidth=.4)
        ax.set_xlim(0, G); ax.set_ylim(0, G); ax.set_zlim(0, G)
        ax.set_box_aspect((1, 1, 1), zoom=1.25); ax.view_init(el, az); ax.set_axis_off()
    fig.subplots_adjust(0, 0, 1, 1, 0.02, 0.02)
    fig.savefig(path, dpi=128); plt.close(fig)
    st["renderable"] = st["drawn"] > 0
    return st
