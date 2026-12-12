"""EVAL-1 Phase 2: Frozen Physical Re-evaluation (P-frozen).

Evaluates every unique valid geometry from unique_structures.jsonl under exact
P-frozen (FROZEN_PROTOCOL.md):
  - World dimension: 20x20x20
  - Tol: 1e-6
  - LP: False
  - Gurobi params: {} (default tolerances, time_limit=None)
  - Strict 3-state mapping: STABLE / UNSTABLE / INDETERMINATE
  - Status 4 (INF_OR_UNBD) disambiguated with DualReductions=0
  - Hook on gp.Model.optimize to record exact residuals, min_c, eq_obj, and
    the tol=0.0 predicate (P-official equivalent on OPTIMAL).
  - Direct vendor official_sa cross-check on all SR-001 structures and every
    structure where tol=0 and tol=1e-6 disagree (0 < max_abs_residual <= 1e-6).
  - Non-valid geometries from precheck are deterministically recorded as
    INDETERMINATE without calling Gurobi.

Resumable via reevaluation_raw.jsonl.
Exports per_structure_results.tsv and per_observation_results.tsv.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path((__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + ""))
OUT = ROOT / "results" / "v3" / "eval1_historical_reevaluation"
EVAL0_DIR = ROOT / "results" / "v3" / "eval0_physics_reconciliation"
VENDOR = ROOT / "vendor" / "BrickGPT" / "src"

for p in (str(VENDOR), str(ROOT), str(EVAL0_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

RAW_JSONL = OUT / "reevaluation_raw.jsonl"
UNIQ_JSONL = OUT / "unique_structures.jsonl"
INV_TSV = OUT / "inventory.tsv"
PER_STRUCT_TSV = OUT / "per_structure_results.tsv"
PER_OBS_TSV = OUT / "per_observation_results.tsv"

WORKERS = int(os.environ.get("WORKERS", "6"))

_VAR_RE = re.compile(
    r"^(force_abs_sum_x|force_abs_sum_y|force_abs_sum_z|torque_abs_sum_1|torque_abs_sum_2|"
    r"force_sum_x|force_sum_y|force_sum_z|torque_sum_1|torque_sum_2)\[(\d+)\]$"
)

STATUS_NAME = {
    1: "LOADED", 2: "OPTIMAL", 3: "INFEASIBLE", 4: "INF_OR_UNBD",
    5: "UNBOUNDED", 6: "CUTOFF", 7: "ITERATION_LIMIT", 8: "NODE_LIMIT",
    9: "TIME_LIMIT", 10: "SOLUTION_LIMIT", 11: "INTERRUPTED", 12: "NUMERIC",
    13: "SUBOPTIMAL",
}


def _extract_diag(model, n_bricks: int, T_: float = 0.98) -> dict:
    st = int(model.Status)
    info = {
        "status": st,
        "status_name": STATUS_NAME.get(st, str(st)),
        "tolerances": {
            "FeasibilityTol": float(model.Params.FeasibilityTol),
            "OptimalityTol": float(model.Params.OptimalityTol),
            "IntFeasTol": float(model.Params.IntFeasTol),
            "MIPGap": float(model.Params.MIPGap),
            "NumericFocus": int(model.Params.NumericFocus),
            "MIPFocus": int(model.Params.MIPFocus),
        },
    }
    if st != 2:
        return info

    info["obj_val"] = float(model.ObjVal)
    per_brick = [{} for _ in range(n_bricks)]
    eq_obj_val = None
    min_c = T_
    max_f_down = 0.0
    axis_map = {
        "force_abs_sum_x": "Fx",
        "force_abs_sum_y": "Fy",
        "force_abs_sum_z": "Fz",
        "torque_abs_sum_1": "T1",
        "torque_abs_sum_2": "T2",
    }
    for v in model.getVars():
        name = v.VarName
        val = float(v.X)
        if name == "eq_obj":
            eq_obj_val = val
            continue
        if "_f_down[" in name:
            c = T_ - val
            if c < min_c:
                min_c = c
            if val > max_f_down:
                max_f_down = val
            continue
        m = _VAR_RE.match(name)
        if m:
            vtype, idx = m.group(1), int(m.group(2))
            if idx < n_bricks and vtype in axis_map:
                per_brick[idx][axis_map[vtype]] = val

    axes = ("Fx", "Fy", "Fz", "T1", "T2")
    brick_maxes = [max((per_brick[i].get(ax, 0.0) for ax in axes), default=0.0) for i in range(n_bricks)]
    max_abs_res = max(brick_maxes, default=0.0)
    info["eq_obj_val"] = eq_obj_val
    info["max_abs_residual"] = max_abs_res
    info["min_c"] = min_c
    info["max_f_down"] = max_f_down
    info["n_bricks_res_gt_0"] = sum(1 for bm in brick_maxes if bm > 0.0)
    info["n_bricks_res_gt_1e6"] = sum(1 for bm in brick_maxes if bm > 1e-6)
    info["tol0_predicate_unstable"] = bool(max_abs_res > 0.0 or min_c <= 0.0)
    info["tol1e6_predicate_unstable"] = bool(max_abs_res > 1e-6 or min_c <= 0.0)
    return info


def _build_quiet_env():
    import gurobipy as gp
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.setParam("LogToConsole", 0)
    env.start()
    return env


_WORKER_ENV = None


def _get_worker_env():
    global _WORKER_ENV
    if _WORKER_ENV is None:
        _WORKER_ENV = _build_quiet_env()
    return _WORKER_ENV


def _local_r2_count(bricks) -> int:
    """Count z>0 bricks with zero overlapping grid cell directly below them (R2 local check)."""
    occupied_by_z = {}
    for b in bricks:
        s = occupied_by_z.setdefault(b.z, set())
        for dx in range(b.h):
            for dy in range(b.w):
                s.add((b.x + dx, b.y + dy))
    n_nosup = 0
    for b in bricks:
        if b.z == 0:
            continue
        below = occupied_by_z.get(b.z - 1, set())
        has_sup = False
        for dx in range(b.h):
            for dy in range(b.w):
                if (b.x + dx, b.y + dy) in below:
                    has_sup = True
                    break
            if has_sup:
                break
        if not has_sup:
            n_nosup += 1
    return n_nosup


def solve_one(item: dict) -> dict:
    import gurobipy as gp
    from brickgpt.data.brick_library import brick_library
    from brickgpt.data.brick_structure import BrickStructure
    import brickgpt.stability_analysis.stability_analysis as official_sa
    import brickexp.stability_patched as patched_sa

    sid = item["struct_id"]
    text = item["canonical_text"]
    s = BrickStructure.from_txt(text)
    geom = s.to_json()
    n_bricks = len(s.bricks)
    n_layers = len(set(b.z for b in s.bricks))
    has_floating = bool(s.has_floating_bricks())
    conn_ok = bool(s.is_connected())
    r2_nosup_cnt = _local_r2_count(s.bricks)

    env = _get_worker_env()
    orig_opt = gp.Model.optimize
    captured = []

    def hooked_opt(self, *a, **k):
        r = orig_opt(self, *a, **k)
        captured.append(_extract_diag(self, n_bricks))
        return r

    def _run_patched(grb_params: dict):
        captured.clear()
        gp.Model.optimize = hooked_opt
        try:
            cfg = patched_sa.StabilityConfig(
                world_dimension=(20, 20, 20),
                tol=1e-6,
                lp=False,
                time_limit=None,
                threads=item.get("_threads"),
                grb_params=grb_params,
                env=env,
            )
            scores, _nv, _nc, total_t, solve_t = patched_sa.stability_score(geom, brick_library, cfg)
            diag = captured[-1] if captured else {"status": 2, "status_name": "OPTIMAL"}
            mx = float(np.max(scores))
            nun = int((scores >= 1.0).sum())
            verdict = "UNSTABLE" if mx >= 1.0 else "STABLE"
            return {
                "verdict": verdict,
                "reason": "optimal_solved",
                "max_score": mx,
                "n_unstable_voxels": nun,
                "total_seconds": round(total_t, 4),
                "solver_seconds": round(solve_t, 4),
                "diag": diag,
                "error": None,
            }
        except RuntimeError as e:
            diag = captured[-1] if captured else {"status": None, "status_name": "ERROR"}
            st = diag.get("status")
            sname = diag.get("status_name", "?")
            if st == 3:
                return {
                    "verdict": "UNSTABLE",
                    "reason": "certified_infeasible",
                    "max_score": None,
                    "n_unstable_voxels": None,
                    "total_seconds": None,
                    "solver_seconds": None,
                    "diag": diag,
                    "error": str(e),
                }
            if st == 5:
                return {
                    "verdict": "INDETERMINATE",
                    "reason": "unbounded_formulation_defect",
                    "formulation_flag": True,
                    "max_score": None,
                    "n_unstable_voxels": None,
                    "total_seconds": None,
                    "solver_seconds": None,
                    "diag": diag,
                    "error": str(e),
                }
            return {
                "verdict": "INDETERMINATE",
                "reason": f"solver_non_optimal_{sname}",
                "max_score": None,
                "n_unstable_voxels": None,
                "total_seconds": None,
                "solver_seconds": None,
                "diag": diag,
                "error": str(e),
            }
        finally:
            gp.Model.optimize = orig_opt

    t0 = time.perf_counter()
    res = _run_patched({})
    # Step 4 disambiguation if status == 4 (INF_OR_UNBD)
    disambiguated = False
    if res["diag"].get("status") == 4:
        res2 = _run_patched({"DualReductions": 0})
        disambiguated = True
        res = res2
        res["reason"] = f"inf_or_unbd_disambiguated_{res['reason']}"

    diag = res["diag"]
    st = diag.get("status")
    # P-official equivalent verdict on OPTIMAL
    if st == 2:
        p_off_equiv = "UNSTABLE" if diag.get("tol0_predicate_unstable") else "STABLE"
    elif res["verdict"] == "UNSTABLE":
        p_off_equiv = "UNSTABLE"
    else:
        p_off_equiv = "INDETERMINATE"

    # Run direct vendor official_sa on SR-001 structures or any residual boundary disagreement (0 < res <= 1e-6)
    is_sr001 = any(src.startswith("SR001_") for src in item["source_experiments"])
    is_boundary_diff = (st == 2 and p_off_equiv != res["verdict"])
    official_direct = None
    if is_sr001 or is_boundary_diff:
        try:
            off_cfg = official_sa.StabilityConfig(world_dimension=(20, 20, 20), print_log=False)
            off_scores, _nv2, _nc2, _tot2, _sol2 = official_sa.stability_score(geom, brick_library, off_cfg)
            off_mx = float(np.max(off_scores))
            off_nun = int((off_scores >= 1.0).sum())
            official_direct = {
                "verdict": "UNSTABLE" if off_mx >= 1.0 else "STABLE",
                "max_score": off_mx,
                "n_unstable_voxels": off_nun,
            }
        except Exception as oe:
            official_direct = {"verdict": "ERROR", "error": str(oe)}

    wall = time.perf_counter() - t0
    return {
        "struct_id": sid,
        "geom_hash": item["geom_hash"],
        "tier": item["tier"],
        "source_experiments": item["source_experiments"],
        "n_bricks": n_bricks,
        "n_layers": n_layers,
        "has_floating_bricks": has_floating,
        "connectivity_ok": conn_ok,
        "n_bricks_no_support_below": r2_nosup_cnt,
        "p_frozen_verdict": res["verdict"],
        "p_frozen_reason": res["reason"],
        "formulation_flag": bool(res.get("formulation_flag", False)),
        "disambiguated_dual_reductions": disambiguated,
        "solver_status": st,
        "solver_status_name": diag.get("status_name"),
        "max_score": res["max_score"],
        "n_unstable_voxels": res["n_unstable_voxels"],
        "eq_obj_val": diag.get("eq_obj_val"),
        "obj_val": diag.get("obj_val"),
        "max_abs_residual": diag.get("max_abs_residual"),
        "min_c": diag.get("min_c"),
        "n_bricks_res_gt_0": diag.get("n_bricks_res_gt_0"),
        "n_bricks_res_gt_1e6": diag.get("n_bricks_res_gt_1e6"),
        "p_official_equiv_verdict": p_off_equiv,
        "official_direct": official_direct,
        "solver_seconds": res["solver_seconds"],
        "wall_seconds": round(wall, 4),
        "error": res.get("error"),
    }


def export_tables():
    """Join raw solved records + precheck-invalid records -> per_structure_results.tsv & per_observation_results.tsv."""
    solved = {}
    if RAW_JSONL.exists():
        with RAW_JSONL.open(encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    rec = json.loads(ln)
                    solved[rec["struct_id"]] = rec

    all_struct_rows = []
    struct_by_id = {}
    with UNIQ_JSONL.open(encoding="utf-8") as f:
        for ln in f:
            if not ln.strip():
                continue
            u = json.loads(ln)
            sid = u["struct_id"]
            if u["precheck_status"] != "valid_geom":
                row = {
                    "struct_id": sid,
                    "geom_hash": "",
                    "tier": u["tier"],
                    "precheck_status": u["precheck_status"],
                    "precheck_first_bad": "" if u["precheck_first_bad"] is None else str(u["precheck_first_bad"]),
                    "n_bricks": str(u["n_bricks"]),
                    "n_layers": "",
                    "connectivity_ok": "",
                    "n_bricks_no_support_below": "",
                    "p_frozen_verdict": "INDETERMINATE",
                    "p_frozen_reason": f"precheck:{u['precheck_status']}",
                    "solver_status": "NOT_RUN",
                    "solver_status_name": "NOT_RUN",
                    "max_score": "",
                    "n_unstable_voxels": "",
                    "eq_obj_val": "",
                    "max_abs_residual": "",
                    "min_c": "",
                    "p_official_equiv_verdict": "INDETERMINATE",
                    "official_direct_verdict": "",
                    "official_direct_max_score": "",
                    "solver_seconds": "",
                    "obs_count": str(u["obs_count"]),
                    "source_experiments": ",".join(u["source_experiments"]),
                }
            else:
                r = solved.get(sid)
                if r is None:
                    continue
                od = r.get("official_direct") or {}
                row = {
                    "struct_id": sid,
                    "geom_hash": r["geom_hash"],
                    "tier": r["tier"],
                    "precheck_status": "valid_geom",
                    "precheck_first_bad": "",
                    "n_bricks": str(r["n_bricks"]),
                    "n_layers": str(r["n_layers"]),
                    "connectivity_ok": str(int(bool(r["connectivity_ok"]))),
                    "n_bricks_no_support_below": str(r["n_bricks_no_support_below"]),
                    "p_frozen_verdict": r["p_frozen_verdict"],
                    "p_frozen_reason": r["p_frozen_reason"],
                    "solver_status": "" if r["solver_status"] is None else str(r["solver_status"]),
                    "solver_status_name": r.get("solver_status_name") or "",
                    "max_score": "" if r["max_score"] is None else f"{r['max_score']:.8f}",
                    "n_unstable_voxels": "" if r["n_unstable_voxels"] is None else str(r["n_unstable_voxels"]),
                    "eq_obj_val": "" if r["eq_obj_val"] is None else f"{r['eq_obj_val']:.12g}",
                    "max_abs_residual": "" if r["max_abs_residual"] is None else f"{r['max_abs_residual']:.12g}",
                    "min_c": "" if r["min_c"] is None else f"{r['min_c']:.8f}",
                    "p_official_equiv_verdict": r["p_official_equiv_verdict"],
                    "official_direct_verdict": od.get("verdict", ""),
                    "official_direct_max_score": "" if od.get("max_score") is None else f"{od['max_score']:.8f}",
                    "solver_seconds": "" if r["solver_seconds"] is None else f"{r['solver_seconds']:.4f}",
                    "obs_count": str(u["obs_count"]),
                    "source_experiments": ",".join(u["source_experiments"]),
                }
            all_struct_rows.append(row)
            struct_by_id[sid] = row

    s_cols = [
        "struct_id", "geom_hash", "tier", "precheck_status", "precheck_first_bad", "n_bricks", "n_layers",
        "connectivity_ok", "n_bricks_no_support_below",
        "p_frozen_verdict", "p_frozen_reason", "solver_status", "solver_status_name",
        "max_score", "n_unstable_voxels", "eq_obj_val", "max_abs_residual", "min_c",
        "p_official_equiv_verdict", "official_direct_verdict", "official_direct_max_score",
        "solver_seconds", "obs_count", "source_experiments",
    ]
    with PER_STRUCT_TSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=s_cols, delimiter="\t")
        w.writeheader()
        w.writerows(all_struct_rows)

    with INV_TSV.open(encoding="utf-8") as f:
        inv_rows = list(csv.DictReader(f, delimiter="\t"))

    extra_cols = [
        "p_frozen_verdict", "p_frozen_reason", "p_frozen_stable", "p_frozen_determinate",
        "p_official_equiv_verdict", "p_official_stable",
        "connectivity_ok", "n_bricks_no_support_below", "n_layers",
        "solver_status", "max_score", "n_unstable_voxels", "max_abs_residual", "min_c",
        "official_direct_verdict", "official_direct_max_score", "solver_seconds",
    ]
    obs_cols = list(inv_rows[0].keys()) + extra_cols
    out_obs = []
    missing_solve = 0
    for inv in inv_rows:
        sr = struct_by_id.get(inv["struct_id"])
        if sr is None:
            missing_solve += 1
            for c in extra_cols:
                inv[c] = ""
        else:
            v = sr["p_frozen_verdict"]
            po = sr["p_official_equiv_verdict"]
            inv["p_frozen_verdict"] = v
            inv["p_frozen_reason"] = sr["p_frozen_reason"]
            inv["p_frozen_stable"] = "1" if v == "STABLE" else "0"
            inv["p_frozen_determinate"] = "1" if v in ("STABLE", "UNSTABLE") else "0"
            inv["p_official_equiv_verdict"] = po
            inv["p_official_stable"] = "1" if po == "STABLE" else "0"
            inv["connectivity_ok"] = sr["connectivity_ok"]
            inv["n_bricks_no_support_below"] = sr["n_bricks_no_support_below"]
            inv["n_layers"] = sr["n_layers"]
            inv["solver_status"] = sr["solver_status"]
            inv["max_score"] = sr["max_score"]
            inv["n_unstable_voxels"] = sr["n_unstable_voxels"]
            inv["max_abs_residual"] = sr["max_abs_residual"]
            inv["min_c"] = sr["min_c"]
            inv["official_direct_verdict"] = sr["official_direct_verdict"]
            inv["official_direct_max_score"] = sr["official_direct_max_score"]
            inv["solver_seconds"] = sr["solver_seconds"]
        out_obs.append(inv)

    with PER_OBS_TSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=obs_cols, delimiter="\t")
        w.writeheader()
        w.writerows(out_obs)

    print(f"Exported per_structure_results.tsv ({len(all_struct_rows)} rows), "
          f"per_observation_results.tsv ({len(out_obs)} rows, unsolved={missing_solve})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=["Tier1_Mandatory", "ALL"], default="ALL")
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--export-only", action="store_true")
    args = ap.parse_args()

    if args.export_only:
        export_tables()
        return

    done_ids = set()
    if RAW_JSONL.exists():
        with RAW_JSONL.open(encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    done_ids.add(json.loads(ln)["struct_id"])

    items = []
    with UNIQ_JSONL.open(encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                u = json.loads(ln)
                if u["precheck_status"] != "valid_geom":
                    continue
                if args.tier == "Tier1_Mandatory" and u["tier"] != "Tier1_Mandatory":
                    continue
                if u["struct_id"] not in done_ids:
                    items.append(u)

    # Tier1 first, then ascending n_bricks so quick jobs finish and log immediately
    items.sort(key=lambda x: (0 if x["tier"] == "Tier1_Mandatory" else 1, x["n_bricks"], x["struct_id"]))
    for it in items:
        it["_threads"] = args.threads if args.threads > 0 else None
    print(f"Already solved: {len(done_ids)}; Todo ({args.tier}): {len(items)} using {args.workers} workers (threads={args.threads})", flush=True)

    if items:
        t_start = time.perf_counter()
        counts = Counter()
        with RAW_JSONL.open("a", encoding="utf-8") as out_f:
            with ProcessPoolExecutor(max_workers=args.workers) as ex:
                futs = {ex.submit(solve_one, it): it for it in items}
                for k, fut in enumerate(as_completed(futs), 1):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    counts[rec["p_frozen_verdict"]] += 1
                    if k % 15 == 0 or k == len(items):
                        el = time.perf_counter() - t_start
                        rate = k / el if el > 0 else 0
                        eta = (len(items) - k) / rate if rate > 0 else 0
                        print(f"[{k}/{len(items)}] elapsed={el:.1f}s eta={eta:.1f}s "
                              f"last={rec['struct_id']} nb={rec['n_bricks']}->{rec['p_frozen_verdict']} "
                              f"({rec['wall_seconds']}s) counts={dict(counts)}", flush=True)

    export_tables()


if __name__ == "__main__":
    main()
