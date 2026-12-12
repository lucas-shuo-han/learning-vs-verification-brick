"""P-frozen solve that also records per-brick residuals, so tol=0 and tol=1e-6 come from one solve."""
import os
import sys
import time

ROOT = os.environ.get("MECH_ROOT") or (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
for p in (os.path.join(ROOT, "vendor", "BrickGPT", "src"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np


def _init():
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        import gurobipy as gp
        global ENV
        ENV = gp.Env(empty=True)
        ENV.setParam("OutputFlag", 0)
        if os.environ.get("GRB_WLSACCESSID"):  # cloud: WLS credentials from platform secrets, never printed
            ENV.setParam("WLSACCESSID", os.environ["GRB_WLSACCESSID"])
            ENV.setParam("WLSSECRET", os.environ["GRB_WLSSECRET"])
            ENV.setParam("LICENSEID", int(os.environ["GRB_LICENSEID"]))
        ENV.start()


def parse(text):
    import re
    out = []
    for l in text.strip().split("\n"):
        m = re.fullmatch(r"(\d+)x(\d+) \((\d+),(\d+),(\d+)\)", l.strip())
        if m is None:
            return None
        out.append(tuple(map(int, m.groups())))
    return out


def solve(text):
    """-> dict(verdict P-frozen, v0 (tol=0), bad6 / bad0: unstable brick indices, floating, connected, resid)."""
    import gurobipy as gp
    from brickexp import stability_patched as sp
    from brickgpt.data.brick_library import brick_library, dimensions_to_brick_id
    from brickgpt.data.brick_structure import Brick, BrickStructure
    if not text.strip():
        return {"verdict": "INDETERMINATE", "reason": "empty_input"}
    bs = parse(text)
    if bs is None:
        return {"verdict": "INDETERMINATE", "reason": "format_error"}
    s = BrickStructure([])
    for h, w, x, y, z in bs:
        try:
            dimensions_to_brick_id(h, w)
        except ValueError:
            return {"verdict": "INDETERMINATE", "reason": "unsupported_dimensions"}
        b = Brick(h=h, w=w, x=x, y=y, z=z)
        if not s.brick_in_bounds(b):
            return {"verdict": "INDETERMINATE", "reason": "out_of_bounds"}
        if s.brick_collides(b):
            return {"verdict": "INDETERMINATE", "reason": "collision"}
        s.add_brick(b)
    fl = [i for i, b in enumerate(s.bricks) if s.brick_floats(b)]
    conn = s.connectivity_scores() if True else None
    badc = sorted({i for i, b in enumerate(s.bricks) if np.any(conn[b.slice] >= 1)} | set(fl))
    n, res, t = len(bs), {}, time.time()
    orig = gp.Model.optimize

    def hook(self, *a, **k):
        r = orig(self, *a, **k)
        res["status"] = int(self.Status)
        if self.Status == 2:
            R = np.zeros(n)
            for v in self.getVars():
                if v.VarName.startswith(("force_abs_sum", "torque_abs_sum")):
                    i = int(v.VarName.split("[")[1][:-1])
                    R[i] = max(R[i], v.X)
            res["R"] = R
        return r
    gp.Model.optimize = hook
    try:
        sc, *_ = sp.stability_score(s.to_json(), brick_library, sp.StabilityConfig(env=ENV, threads=1))
    except RuntimeError as e:
        st = res.get("status")
        return {"verdict": "UNSTABLE" if st == 3 else "INDETERMINATE", "reason": f"solver_{st}", "conn": not badc,
                "sec": time.time() - t, "err": str(e)[:80]}
    finally:
        gp.Model.optimize = orig
    bad6 = [i for i, b in enumerate(s.bricks) if np.any(sc[b.slice] >= 1)]
    bad0 = sorted(set(bad6) | {int(i) for i in np.flatnonzero(res["R"] > 0)})
    return {"verdict": "UNSTABLE" if bad6 else "STABLE", "reason": "optimal", "v0": "UNSTABLE" if bad0 else "STABLE",
            "bad6": bad6, "bad0": bad0, "badc": badc, "floating": fl, "conn": not badc, "max_resid": float(res["R"].max()),
            "n": n, "sec": round(time.time() - t, 2)}
