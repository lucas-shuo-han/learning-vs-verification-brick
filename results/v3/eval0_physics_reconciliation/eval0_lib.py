"""EVAL-0 shared harness: run the official and the project's patched stability analysis
on identical normalized geometry, capturing solver status and residual diagnostics.

Design notes (do not change the physics):
* `official`  = vendor/BrickGPT/src/brickgpt/stability_analysis/stability_analysis.py,
  imported unmodified. Its only status handling is `if Status != OPTIMAL: return ones`.
* `patched`   = brickexp/stability_patched.py, the project's copy. Identical formulation;
  differences are (i) residual test `> tol` instead of `> 0`, (ii) raises on non-optimal,
  (iii) optional TimeLimit/Threads/NumericFocus, (iv) optional pure-LP reformulation.
  Running it with tol=0.0 must reproduce the official verdict; that equivalence is tested.
* Solver status is captured by monkeypatching gurobipy.Model.optimize, so the official
  function needs no modification to reveal whether a 1.0 came from a real solve.
"""
from __future__ import annotations

import os
import re
import sys
import time
import traceback

import numpy as np

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
VENDOR = os.path.join(ROOT, 'vendor', 'BrickGPT', 'src')
for p in (VENDOR, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import gurobipy as gp  # noqa: E402

_STATUS: list[int] = []
_ORIG_OPTIMIZE = gp.Model.optimize


def _optimize(self, *a, **k):  # noqa: ANN001
    r = _ORIG_OPTIMIZE(self, *a, **k)
    try:
        _STATUS.append(int(self.Status))
    except Exception:  # noqa: BLE001
        _STATUS.append(-999)
    return r


gp.Model.optimize = _optimize

from brickgpt.data.brick_structure import Brick, BrickStructure  # noqa: E402
from brickgpt.data.brick_library import brick_library  # noqa: E402
import brickgpt.stability_analysis.stability_analysis as official_sa  # noqa: E402
import brickexp.stability_patched as patched_sa  # noqa: E402

STATUS_NAME = {
    1: 'LOADED', 2: 'OPTIMAL', 3: 'INFEASIBLE', 4: 'INF_OR_UNBD', 5: 'UNBOUNDED',
    6: 'CUTOFF', 7: 'ITERATION_LIMIT', 8: 'NODE_LIMIT', 9: 'TIME_LIMIT', 10: 'SOLUTION_LIMIT',
    11: 'INTERRUPTED', 12: 'NUMERIC', 13: 'SUBOPTIMAL', 14: 'INPROGRESS', 15: 'USER_OBJ_LIMIT',
    16: 'WORK_LIMIT', 17: 'MEM_LIMIT', -999: 'UNKNOWN',
}

LINE = re.compile(r'(\d+)x(\d+) \((\d+),(\d+),(\d+)\)')


def parse(txt: str) -> list[tuple[int, int, int, int, int]]:
    out = []
    for m in LINE.finditer(txt):
        out.append(tuple(int(x) for x in m.groups()))  # type: ignore[arg-type]
    return out


def bricks_from_tuples(bs) -> list[Brick]:
    return [Brick(h=h, w=w, x=x, y=y, z=z) for h, w, x, y, z in bs]


def norm_geometry(bs) -> dict:
    """Canonical geometry handed to both implementations (identical object)."""
    return BrickStructure(bricks_from_tuples(bs)).to_json()


def roundtrip_ok(bs) -> tuple[bool, str]:
    """Text -> bricks -> text must be byte-identical (coordinate normalization check)."""
    text = ''.join(f'{h}x{w} ({x},{y},{z})\n' for h, w, x, y, z in bs)
    back = BrickStructure(bricks_from_tuples(bs)).to_txt()
    return back == text, back[:200]


def _verdict(scores: np.ndarray, n_unstable_threshold: float = 1.0) -> tuple[str, float, int]:
    mx = float(np.max(scores))
    n_unstable = int((scores >= n_unstable_threshold).sum())
    return ('UNSTABLE' if n_unstable > 0 else 'STABLE'), mx, n_unstable


def run_official(bs, world_dim: int = 20) -> dict:
    """Vendor code path, unmodified. Returns verdict + captured solver status."""
    geom = norm_geometry(bs)
    _STATUS.clear()
    t0 = time.time()
    rec = {'impl': 'official', 'n_bricks': len(bs)}
    try:
        scores, nv, nc, total_t, solve_t = official_sa.stability_score(
            geom, brick_library, official_sa.StabilityConfig(world_dimension=(world_dim,) * 3))
        v, mx, nun = _verdict(scores)
        rec.update({'verdict': v, 'max_score': mx, 'n_unstable_voxels': nun,
                    'status': _STATUS[-1] if _STATUS else None,
                    'status_name': STATUS_NAME.get(_STATUS[-1] if _STATUS else -999, '?'),
                    'solver_seconds': round(solve_t, 3), 'n_vars': nv, 'n_constr': nc,
                    'error': None})
        # An all-ones return from the non-optimal branch is indistinguishable from a real
        # 1.0 verdict by scores alone; status tells them apart.
        if rec['status'] is not None and rec['status'] != 2:
            rec['verdict'] = 'INDETERMINATE' if rec['status'] in (7, 9, 11, 12) else 'UNSTABLE'
            rec['note'] = ('non-optimal -> vendor returns np.ones; classified by status, '
                           'not by score')
    except Exception as e:  # noqa: BLE001
        rec.update({'verdict': 'INDETERMINATE', 'error': f'{type(e).__name__}: {e}',
                    'status': _STATUS[-1] if _STATUS else None,
                    'status_name': STATUS_NAME.get(_STATUS[-1] if _STATUS else -999, '?'),
                    'max_score': None, 'n_unstable_voxels': None,
                    'trace': traceback.format_exc()[-400:]})
    rec['wall_seconds'] = round(time.time() - t0, 2)
    return rec


def run_patched(bs, tol: float = 1e-6, lp: bool = False, grb_params: dict | None = None,
                world_dim: int = 20, time_limit: float | None = None) -> dict:
    geom = norm_geometry(bs)
    _STATUS.clear()
    t0 = time.time()
    rec = {'impl': f'patched(tol={tol:g},lp={int(lp)})', 'n_bricks': len(bs), 'tol': tol, 'lp': lp}
    try:
        cfg = patched_sa.StabilityConfig(world_dimension=(world_dim,) * 3, tol=tol, lp=lp,
                                         time_limit=time_limit,
                                         grb_params=grb_params if grb_params is not None else {})
        scores, nv, nc, total_t, solve_t = patched_sa.stability_score(geom, brick_library, cfg)
        v, mx, nun = _verdict(scores)
        rec.update({'verdict': v, 'max_score': mx, 'n_unstable_voxels': nun,
                    'status': _STATUS[-1] if _STATUS else None,
                    'status_name': STATUS_NAME.get(_STATUS[-1] if _STATUS else -999, '?'),
                    'solver_seconds': round(solve_t, 3), 'n_vars': nv, 'n_constr': nc,
                    'error': None})
    except Exception as e:  # noqa: BLE001
        rec.update({'verdict': 'INDETERMINATE', 'error': f'{type(e).__name__}: {e}',
                    'status': _STATUS[-1] if _STATUS else None,
                    'status_name': STATUS_NAME.get(_STATUS[-1] if _STATUS else -999, '?'),
                    'max_score': None, 'n_unstable_voxels': None})
    rec['wall_seconds'] = round(time.time() - t0, 2)
    return rec


def connectivity(bs) -> dict:
    s = BrickStructure(bricks_from_tuples(bs))
    return {'floating': bool(s.has_floating_bricks()), 'collisions': bool(s.has_collisions()),
            'connected': bool(s.is_connected())}


def diagnose(bs, with_patched: bool = True) -> dict:
    """Full audit row for one structure."""
    row = {'n_bricks': len(bs)}
    rt_ok, rt_txt = roundtrip_ok(bs)
    row['roundtrip_ok'] = rt_ok
    if not rt_ok:
        row['roundtrip_sample'] = rt_txt
    row.update({f'conn_{k}': v for k, v in connectivity(bs).items()})
    row['official'] = run_official(bs)
    row['official_tol0'] = run_patched(bs, tol=0.0)
    if with_patched:
        row['patched'] = run_patched(bs, tol=1e-6)
    return row


def diagnose_light(bs) -> dict:
    """official + patched only (tol=0 replicate is run separately on disagreements)."""
    row = {'n_bricks': len(bs)}
    rt_ok, rt_txt = roundtrip_ok(bs)
    row['roundtrip_ok'] = rt_ok
    if not rt_ok:
        row['roundtrip_sample'] = rt_txt
    row.update({f'conn_{k}': v for k, v in connectivity(bs).items()})
    row['official'] = run_official(bs)
    row['patched'] = run_patched(bs, tol=1e-6)
    row['official_tol0'] = {}
    return row
