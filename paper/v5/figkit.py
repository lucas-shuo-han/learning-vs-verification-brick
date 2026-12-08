"""Figure design system for the V2 paper, plus a vector brick renderer.

Design tokens (the same in every figure):
  width   : NeurIPS text width 5.5 in (full) / 2.65 in (half)
  type    : Arial; 7 pt labels, 6.3 pt ticks and annotations, 8 pt bold panel letters, never below 5.5 pt
  lines   : data 1.2 pt, axes 0.6 pt, reference lines 0.6 pt dashed in grey
  colour  : one hue per correction mechanism, validated for colour-vision deficiency
            (dataviz validate_palette.js: lightness, chroma, CVD and normal-vision checks pass)
  render  : bricks in one neutral clay tone; colour only marks a property (floating / extra piece)
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

W_FULL, W_HALF = 5.5, 2.65
INK, MUTED, FAINT, GRID = '#222222', '#6B6B6B', '#A8A8A8', '#E6E6E6'
MECH = {'none': '#9A9A9A', 'official': '#2F6DB5', 'support': '#C8661A', 'rollback': '#2A9D8F', 'both': '#8E5BA8'}
GROUP = {'N': 'none', 'R': 'none', 'H': 'official', 'S': 'support', 'G6': 'rollback', 'G0': 'rollback',
         'C': 'rollback', 'X': 'rollback', 'SG': 'both'}
NAME = {'N': 'No rejection', 'R': 'Rejection, fixed T', 'H': 'First-pass sampler', 'S': 'Support rule',
        'G6': 'Rollback, P-frozen', 'G0': 'Rollback, official test', 'C': 'Rollback, connectivity',
        'X': 'Restart', 'SG': 'Support rule + rollback'}
# brick render tones
CLAY, PIECE, FLOAT = '#CFC8BC', '#9FB4CC', '#D1495B'


def setup():
    plt.rcParams.update({
        'font.family': 'Arial', 'font.size': 7, 'axes.labelsize': 7, 'axes.titlesize': 7,
        'xtick.labelsize': 6.3, 'ytick.labelsize': 6.3, 'legend.fontsize': 6.3,
        'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
        'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'xtick.major.pad': 2, 'ytick.major.pad': 2,
        'axes.edgecolor': '#555555', 'xtick.color': '#444444', 'ytick.color': '#444444',
        'axes.labelcolor': INK, 'text.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
        'lines.linewidth': 1.2, 'pdf.fonttype': 42, 'svg.fonttype': 'none', 'savefig.dpi': 400,
        'legend.frameon': False, 'axes.titlelocation': 'left', 'axes.titlepad': 4})


def letter(ax, s, x=-0.02, y=1.0):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=8, fontweight='bold', va='bottom', ha='right')


def save(fig, out, name):
    os.makedirs(out, exist_ok=True)
    for ext in ('pdf', 'svg', 'png'):
        fig.savefig(os.path.join(out, f'{name}.{ext}'), bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)


# ---------------------------------------------------------------- bricks
def parse(text):
    out = []
    for line in text.strip().splitlines():
        d, p = line.split(' ')
        h, w = map(int, d.split('x'))
        x, y, z = map(int, p.strip('()').split(','))
        out.append((h, w, x, y, z))
    return out


def cells(b):
    h, w, x, y, z = b
    return [(i, j, z) for i in range(x, x + h) for j in range(y, y + w)]


def components(br):
    """Stud-connected components (vertical overlap) and the set of ground-connected bricks."""
    owner = {p: k for k, b in enumerate(br) for p in cells(b)}
    par = list(range(len(br)))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for k, b in enumerate(br):
        for i, j, z in cells(b):
            o = owner.get((i, j, z - 1))
            if o is not None:
                par[f(k)] = f(o)
    roots = [f(k) for k in range(len(br))]
    grounded_roots = {roots[k] for k, b in enumerate(br) if b[4] == 0}
    size = {}
    for r in roots:
        size[r] = size.get(r, 0) + 1
    main = max(grounded_roots, key=lambda r: size[r]) if grounded_roots else None
    return roots, grounded_roots, main


def _shade(hexc, f):
    c = np.array(matplotlib.colors.to_rgb(hexc))
    return tuple(np.clip(c * f, 0, 1)) if f <= 1 else tuple(np.clip(c + (1 - c) * (f - 1), 0, 1))


def render(ax, br, rot=0, stud=True, mark=True, colors=None, plate=None, alpha=None):
    """Isometric vector render. Painter's order over unit voxels; brick borders drawn as inset seams.
    Colour: main grounded piece = clay, other grounded pieces = blue-grey, never-grounded bricks = red."""
    roots, groots, main = components(br)
    col = []
    for k in range(len(br)):
        r = roots[k]
        col.append(CLAY if (not mark or r == main) else (PIECE if r in groots else FLOAT))
    if colors is not None:
        col = list(colors)
    own = {}
    for k, b in enumerate(br):
        for (i, j, z) in cells(b):
            for _ in range(rot):
                i, j = j, 19 - i
            own[(i, j, z)] = k
    c30, s30 = np.cos(np.pi / 6), np.sin(np.pi / 6)

    def P(x, y, z):
        return ((x - y) * c30, z * 1.2 - (x + y) * s30)
    polys, fcs = [], []
    seam = 0.07
    if plate:
        x0, y0, x1, y1 = plate
        polys.append([P(x0, y0, 0), P(x1, y0, 0), P(x1, y1, 0), P(x0, y1, 0)]); fcs.append(matplotlib.colors.to_rgb('#EEEBE5'))
    # faces: +z top, +x, +y   (viewer at +x,+y,+z)
    FACES = {
        'z': (lambda i, j, z: [(i, j, z + 1), (i + 1, j, z + 1), (i + 1, j + 1, z + 1), (i, j + 1, z + 1)], (0, 0, 1), 1.0,
              [((1, 0, 0), 1), ((-1, 0, 0), 3), ((0, 1, 0), 2), ((0, -1, 0), 0)]),
        'x': (lambda i, j, z: [(i + 1, j, z), (i + 1, j + 1, z), (i + 1, j + 1, z + 1), (i + 1, j, z + 1)], (1, 0, 0), 0.80,
              [((0, -1, 0), 3), ((0, 1, 0), 1), ((0, 0, -1), 0), ((0, 0, 1), 2)]),
        'y': (lambda i, j, z: [(i, j + 1, z), (i + 1, j + 1, z), (i + 1, j + 1, z + 1), (i, j + 1, z + 1)], (0, 1, 0), 0.62,
              [((-1, 0, 0), 3), ((1, 0, 0), 1), ((0, 0, -1), 0), ((0, 0, 1), 2)]),
    }
    for v in sorted(own, key=lambda p: (p[0] + p[1] + p[2], p[2])):
        k = own[v]; i, j, z = v
        for name, (corner, nrm, lum, nb) in FACES.items():
            if (i + nrm[0], j + nrm[1], z + nrm[2]) in own:
                continue
            q = np.array(corner(i, j, z), float)
            # seam on edges where the in-plane neighbour belongs to another brick
            inset = q.copy()
            ctr = q.mean(0)
            for (d, edge) in nb:
                nbv = (i + d[0], j + d[1], z + d[2])
                if own.get(nbv) != k:
                    a, b = edge, (edge + 1) % 4
                    for e in (a, b):
                        inset[e] = inset[e] - np.array(d) * seam
            polys.append([P(*p) for p in q]); fcs.append(_shade(col[k], lum * 0.62))
            polys.append([P(*p) for p in inset]); fcs.append(_shade(col[k], lum))
            if name == 'z' and stud:
                cx, cy = P(i + .5, j + .5, z + 1)
                t = np.linspace(0, 2 * np.pi, 18)
                ex, ey = 0.30 * np.cos(t) * c30 * 1.15, 0.30 * np.sin(t) * 0.58
                polys.append(list(zip(cx + ex, cy + ey + 0.04))); fcs.append(_shade(col[k], 0.70))
                polys.append(list(zip(cx + ex, cy + ey + 0.19))); fcs.append(_shade(col[k], 1.10))
    ax.add_collection(PolyCollection(polys, facecolors=fcs, edgecolors='none', antialiased=True))
    a = np.array([pt for p in polys for pt in p])
    ax.set_xlim(a[:, 0].min() - .3, a[:, 0].max() + .3); ax.set_ylim(a[:, 1].min() - .3, a[:, 1].max() + .3)
    ax.set_aspect('equal'); ax.axis('off')
    return a
