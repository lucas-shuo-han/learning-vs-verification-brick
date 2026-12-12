"""EVAL-0 Phase 3: Detailed numerical diagnostics on all official vs patched disagreements.

Captures directly from the Gurobi Model before model.close():
  - Gurobi status & status name
  - Objective value (model.ObjVal) and equilibrium residual objective (eq_obj.X)
  - Per-brick and global maximum absolute residuals (from force_abs_sum_* and torque_abs_sum_*)
  - Per-axis maximum residuals (Fx, Fy, Fz, T1, T2) and count of bricks with residual > 0 vs > tol
  - Minimum friction margin min_c = min(T_ - f_down)
  - Exact vendor decision predicate (> 0) and patched decision predicate (> 1e-6)
  - Relevant Gurobi solver tolerances (FeasibilityTol, OptimalityTol, IntFeasTol, MIPGap, etc.)
  - Residual-based threshold sweep across [0, 1e-12, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4]
  - Verification that patched(tol=0.0) matches official verdict

Resumable via discrepancy_atlas/disagreements_diagnostics.jsonl.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pyarrow as pa

OUT = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.join(OUT, 'discrepancy_atlas')
os.makedirs(ATLAS, exist_ok=True)
ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
BASE = os.path.join(ROOT, 'data', 'hf_cache', 'AvaLovelace___stable_text2_brick')
RAW_JSONL = os.path.join(OUT, 'reference_200_raw.jsonl')
DIAG_JSONL = os.path.join(ATLAS, 'disagreements_diagnostics.jsonl')
DIAG_JSON = os.path.join(ATLAS, 'disagreements_detailed.json')
DIAG_TSV = os.path.join(ATLAS, 'disagreements_detailed.tsv')

WORKERS = int(os.environ.get('WORKERS', '6'))
SWEEP_TOLS = [0.0, 1e-12, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4]

_VAR_RE = re.compile(
    r'^(force_abs_sum_x|force_abs_sum_y|force_abs_sum_z|torque_abs_sum_1|torque_abs_sum_2|'
    r'force_sum_x|force_sum_y|force_sum_z|torque_sum_1|torque_sum_2)\[(\d+)\]$'
)


def _extract_model_diagnostics(model, n_bricks: int, T_: float = 0.98) -> dict:
    """Extract objective, residuals, min_c, and solver tolerances before model.close()."""
    status = int(model.Status)
    info = {
        'status': status,
        'tolerances': {
            'FeasibilityTol': float(model.Params.FeasibilityTol),
            'OptimalityTol': float(model.Params.OptimalityTol),
            'IntFeasTol': float(model.Params.IntFeasTol),
            'MIPGap': float(model.Params.MIPGap),
            'MIPGapAbs': float(model.Params.MIPGapAbs),
            'BarConvTol': float(model.Params.BarConvTol),
            'NumericFocus': int(model.Params.NumericFocus),
            'MIPFocus': int(model.Params.MIPFocus),
            'IterationLimit': float(model.Params.IterationLimit),
            'ScaleFlag': int(model.Params.ScaleFlag),
        },
    }
    if status != 2:  # Not OPTIMAL
        info['obj_val'] = None
        info['eq_obj_val'] = None
        return info

    info['obj_val'] = float(model.ObjVal)
    per_brick = {i: {} for i in range(n_bricks)}
    signed_per_brick = {i: {} for i in range(n_bricks)}
    eq_obj_val = None
    sum_f_up_val = None
    sum_brick_max_f_down_val = None
    min_c = T_
    max_f_down = 0.0

    axis_map = {
        'force_abs_sum_x': 'Fx',
        'force_abs_sum_y': 'Fy',
        'force_abs_sum_z': 'Fz',
        'torque_abs_sum_1': 'T1',
        'torque_abs_sum_2': 'T2',
    }
    signed_map = {
        'force_sum_x': 'Fx_signed',
        'force_sum_y': 'Fy_signed',
        'force_sum_z': 'Fz_signed',
        'torque_sum_1': 'T1_signed',
        'torque_sum_2': 'T2_signed',
    }

    for v in model.getVars():
        name = v.VarName
        val = float(v.X)
        if name == 'eq_obj':
            eq_obj_val = val
            continue
        if name == 'sum_f_up':
            sum_f_up_val = val
            continue
        if name == 'sum_brick_max_f_down':
            sum_brick_max_f_down_val = val
            continue
        if '_f_down[' in name:
            c = T_ - val
            if c < min_c:
                min_c = c
            if val > max_f_down:
                max_f_down = val
            continue
        m = _VAR_RE.match(name)
        if m:
            vtype, idx = m.group(1), int(m.group(2))
            if idx < n_bricks:
                if vtype in axis_map:
                    per_brick[idx][axis_map[vtype]] = val
                elif vtype in signed_map:
                    signed_per_brick[idx][signed_map[vtype]] = val

    axes = ('Fx', 'Fy', 'Fz', 'T1', 'T2')
    axis_max = {ax: max((per_brick[i].get(ax, 0.0) for i in range(n_bricks)), default=0.0) for ax in axes}
    signed_axis_max = {
        ax: max((abs(signed_per_brick[i].get(f'{ax}_signed', 0.0)) for i in range(n_bricks)), default=0.0)
        for ax in axes
    }
    brick_maxes = [max((per_brick[i].get(ax, 0.0) for ax in axes), default=0.0) for i in range(n_bricks)]
    max_abs_res = max(brick_maxes, default=0.0)
    max_signed_abs_res = max(signed_axis_max.values(), default=0.0)

    nonzero_bricks = []
    for i in range(n_bricks):
        r = {ax: per_brick[i].get(ax, 0.0) for ax in axes}
        b_max = max(r.values())
        if b_max > 0.0:
            nonzero_bricks.append({
                'brick_idx': i,
                'max_abs_res': b_max,
                **r,
                **{f'{ax}_signed': signed_per_brick[i].get(f'{ax}_signed', 0.0) for ax in axes},
            })
    nonzero_bricks.sort(key=lambda d: -d['max_abs_res'])

    tol_sweep_from_residuals = {}
    for t in SWEEP_TOLS:
        n_fail_bricks = sum(1 for bm in brick_maxes if bm > t)
        verdict_t = 'UNSTABLE' if (n_fail_bricks > 0 or min_c <= 0.0) else 'STABLE'
        tol_sweep_from_residuals[f'{t:g}'] = {
            'verdict': verdict_t,
            'n_bricks_above_tol': n_fail_bricks,
        }

    flip_tol = next((t for t in SWEEP_TOLS if tol_sweep_from_residuals[f'{t:g}']['verdict'] == 'STABLE'), None)

    info.update({
        'eq_obj_val': eq_obj_val,
        'sum_f_up_val': sum_f_up_val,
        'sum_brick_max_f_down_val': sum_brick_max_f_down_val,
        'max_abs_residual': max_abs_res,
        'max_signed_abs_residual': max_signed_abs_res,
        'axis_max_abs_residuals': axis_max,
        'axis_max_signed_abs_residuals': signed_axis_max,
        'min_c': min_c,
        'max_f_down': max_f_down,
        'n_bricks_res_gt_0': sum(1 for bm in brick_maxes if bm > 0.0),
        'n_bricks_res_gt_1e6': sum(1 for bm in brick_maxes if bm > 1e-6),
        'top_nonzero_bricks': nonzero_bricks[:10],
        'n_nonzero_bricks_total': len(nonzero_bricks),
        'vendor_predicate_triggered': bool(max_abs_res > 0.0 or min_c <= 0.0),
        'patched_predicate_triggered': bool(max_abs_res > 1e-6 or min_c <= 0.0),
        'tol_sweep_from_residuals': tol_sweep_from_residuals,
        'flips_to_stable_at_tol': flip_tol,
    })
    return info


def worker(item: tuple) -> dict:
    idx, sid, category, n_bricks_expected, height, bricks_txt, orig_off, orig_pat, run_tol0 = item
    sys.path.insert(0, OUT)
    import gurobipy as gp
    import eval0_lib as el

    captured: list[dict] = []
    orig_opt = el._ORIG_OPTIMIZE

    def hooked_opt(self, *a, **k):
        r = orig_opt(self, *a, **k)
        try:
            el._STATUS.append(int(self.Status))
        except Exception:
            el._STATUS.append(-999)
        captured.append(_extract_model_diagnostics(self, len(bs)))
        return r

    bs = el.parse(bricks_txt)
    assert len(bs) == n_bricks_expected, (sid, len(bs), n_bricks_expected)

    gp.Model.optimize = hooked_opt
    try:
        captured.clear()
        off_rec = el.run_official(bs)
        off_diag = captured[-1] if captured else {}

        if run_tol0:
            captured.clear()
            tol0_rec = el.run_patched(bs, tol=0.0)
            tol0_diag = captured[-1] if captured else {}
        else:
            tol0_rec = {}
            tol0_diag = {}

        captured.clear()
        pat_rec = el.run_patched(bs, tol=1e-6)
        pat_diag = captured[-1] if captured else {}
    finally:
        gp.Model.optimize = el._optimize

    return {
        'idx': idx,
        'structure_id': sid,
        'category': category,
        'n_bricks': len(bs),
        'height': height,
        'original_raw_official_verdict': orig_off,
        'original_raw_patched_verdict': orig_pat,
        'official_verdict': off_rec.get('verdict'),
        'official_status': off_rec.get('status'),
        'official_status_name': off_rec.get('status_name'),
        'official_max_score': off_rec.get('max_score'),
        'official_n_unstable': off_rec.get('n_unstable_voxels'),
        'official_predicate': 'any(|Fx|,|Fy|,|Fz|,|T1|,|T2| > 0) or (min_c <= 0)',
        'official_diag': off_diag,
        'tol0_ran': run_tol0,
        'tol0_verdict': tol0_rec.get('verdict'),
        'tol0_status_name': tol0_rec.get('status_name'),
        'tol0_max_score': tol0_rec.get('max_score'),
        'tol0_n_unstable': tol0_rec.get('n_unstable_voxels'),
        'tol0_diag': tol0_diag,
        'patched_verdict': pat_rec.get('verdict'),
        'patched_status': pat_rec.get('status'),
        'patched_status_name': pat_rec.get('status_name'),
        'patched_max_score': pat_rec.get('max_score'),
        'patched_n_unstable': pat_rec.get('n_unstable_voxels'),
        'patched_predicate': 'any(|Fx|,|Fy|,|Fz|,|T1|,|T2| > 1e-6) or (min_c <= 0)',
        'patched_diag': pat_diag,
    }


def load_bricks_map() -> dict[str, str]:
    for dirpath, _d, files in os.walk(BASE):
        for fn in files:
            if fn == 'stable_text2_brick-test.arrow':
                tbl = pa.ipc.open_stream(pa.memory_map(os.path.join(dirpath, fn))).read_all()
                return {r['structure_id']: r['bricks']
                        for r in tbl.select(['structure_id', 'bricks']).to_pylist()}
    raise SystemExit('test shard not found')


def main():
    raw_rows = [json.loads(l) for l in open(RAW_JSONL, encoding='utf-8') if l.strip()]
    dis = sorted([r for r in raw_rows if r['official_verdict'] != r['patched_verdict']],
                 key=lambda r: r['idx'])
    print(f'Total raw rows: {len(raw_rows)}, disagreements: {len(dis)}', flush=True)

    done = {}
    if os.path.exists(DIAG_JSONL):
        for line in open(DIAG_JSONL, encoding='utf-8'):
            if line.strip():
                rec = json.loads(line)
                done[rec['structure_id']] = rec
    print(f'Already diagnosed: {len(done)}', flush=True)

    bricks_map = load_bricks_map()
    smallest_15 = {r['structure_id'] for r in sorted(dis, key=lambda x: (x['n_bricks'], x['idx']))[:15]}
    todo = [
        (r['idx'], r['structure_id'], r['category'], r['n_bricks'], r['height'],
         bricks_map[r['structure_id']], r['official_verdict'], r['patched_verdict'],
         r['structure_id'] in smallest_15)
        for r in dis if r['structure_id'] not in done
    ]
    print(f'To diagnose: {len(todo)} (workers={WORKERS}, tol0_subset={len(smallest_15)})', flush=True)

    if todo:
        with open(DIAG_JSONL, 'a', encoding='utf-8') as f, ProcessPoolExecutor(max_workers=WORKERS) as ex:
            futs = {ex.submit(worker, t): t for t in todo}
            n = 0
            for fut in as_completed(futs):
                rec = fut.result()
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
                done[rec['structure_id']] = rec
                n += 1
                od = rec['official_diag']
                pd = rec['patched_diag']
                print(
                    f"[{n}/{len(todo)}] idx={rec['idx']} {rec['category']} n={rec['n_bricks']} "
                    f"off={rec['official_verdict']} pat={rec['patched_verdict']} tol0={rec.get('tol0_verdict')} "
                    f"off_max_res={od.get('max_abs_residual'):.3e} pat_max_res={pd.get('max_abs_residual'):.3e} "
                    f"flip_tol={od.get('flips_to_stable_at_tol')}",
                    flush=True,
                )

    all_recs = sorted([done[r['structure_id']] for r in dis], key=lambda r: r['idx'])
    tol0_recs = [r for r in all_recs if r.get('tol0_ran')]
    summary = {
        'n_total_raw': len(raw_rows),
        'n_disagreements': len(all_recs),
        'tol0_subset_n': len(tol0_recs),
        'reproduced_official_equals_tol0_in_subset': sum(
            1 for r in tol0_recs if r['official_verdict'] == r['tol0_verdict']
        ),
        'all_statuses_optimal': all(
            r['official_status_name'] == 'OPTIMAL' and r['patched_status_name'] == 'OPTIMAL'
            for r in all_recs
        ),
        'official_max_abs_residual_range': [
            min(r['official_diag']['max_abs_residual'] for r in all_recs),
            max(r['official_diag']['max_abs_residual'] for r in all_recs),
        ] if all_recs else None,
        'patched_max_abs_residual_range': [
            min(r['patched_diag']['max_abs_residual'] for r in all_recs),
            max(r['patched_diag']['max_abs_residual'] for r in all_recs),
        ] if all_recs else None,
        'flip_tol_distribution_from_official_residuals': dict(
            Counter(str(r['official_diag'].get('flips_to_stable_at_tol')) for r in all_recs)
        ),
        'flip_tol_distribution_from_patched_residuals': dict(
            Counter(str(r['patched_diag'].get('flips_to_stable_at_tol')) for r in all_recs)
        ),
        'all_min_c_positive': all(
            r['official_diag']['min_c'] > 0 and r['patched_diag']['min_c'] > 0 for r in all_recs
        ),
        'tolerances_observed': all_recs[0]['official_diag']['tolerances'] if all_recs else None,
        'cases': all_recs,
    }
    with open(DIAG_JSON, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)

    tsv_cols = [
        'idx', 'structure_id', 'category', 'n_bricks', 'height',
        'official_verdict', 'patched_verdict', 'tol0_verdict', 'status',
        'off_obj_val', 'off_eq_obj', 'off_max_abs_res', 'off_fx_max', 'off_fy_max', 'off_fz_max',
        'off_t1_max', 'off_t2_max', 'off_min_c', 'off_n_bricks_gt_0', 'off_n_bricks_gt_1e6', 'off_flip_tol',
        'pat_obj_val', 'pat_eq_obj', 'pat_max_abs_res', 'pat_min_c', 'pat_flip_tol',
        'FeasibilityTol', 'OptimalityTol', 'IntFeasTol',
    ]
    with open(DIAG_TSV, 'w', encoding='utf-8') as f:
        f.write('\t'.join(tsv_cols) + '\n')
        for r in all_recs:
            od = r['official_diag']
            pd = r['patched_diag']
            ax = od.get('axis_max_abs_residuals', {})
            tols = od.get('tolerances', {})
            vals = [
                r['idx'], r['structure_id'], r['category'], r['n_bricks'], r['height'],
                r['official_verdict'], r['patched_verdict'], r['tol0_verdict'], r['official_status_name'],
                od.get('obj_val'), od.get('eq_obj_val'), od.get('max_abs_residual'),
                ax.get('Fx'), ax.get('Fy'), ax.get('Fz'), ax.get('T1'), ax.get('T2'),
                od.get('min_c'), od.get('n_bricks_res_gt_0'), od.get('n_bricks_res_gt_1e6'),
                od.get('flips_to_stable_at_tol'),
                pd.get('obj_val'), pd.get('eq_obj_val'), pd.get('max_abs_residual'),
                pd.get('min_c'), pd.get('flips_to_stable_at_tol'),
                tols.get('FeasibilityTol'), tols.get('OptimalityTol'), tols.get('IntFeasTol'),
            ]
            f.write('\t'.join(str(v) for v in vals) + '\n')
    print(f'Wrote {DIAG_JSON} and {DIAG_TSV}', flush=True)


if __name__ == '__main__':
    main()
