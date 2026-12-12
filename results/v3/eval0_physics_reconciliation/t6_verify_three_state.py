"""EVAL-0 Phase 4: Audit and verify the Three-State Classification Protocol.

Tests:
  1. Legacy vendor behavior (`stability_analysis.py:472-474`) on non-OPTIMAL solver states
     and its downstream effect on `BrickGPT._remove_all_bricks_after_first_unstable_brick`.
  2. Patched solver (`brickexp/stability_patched.py`) raising on non-OPTIMAL solver states
     (never returning `np.ones()`), verified both with real Gurobi triggers (e.g.
     IterationLimit=1) and status-code injection across all relevant Gurobi statuses.
  3. Reference P-frozen three-state classifier verifying:
     - Invalid geometry (empty, format, unsupported brick dims, out_of_bounds, collision)
       is rejected BEFORE Gurobi solving -> INDETERMINATE.
     - OPTIMAL -> STABLE if scores.max() < 1 else UNSTABLE.
     - INFEASIBLE (3) / INF_OR_UNBD (4) -> UNSTABLE (only if certified infeasible; note
       INF_OR_UNBD requires disambiguation or conservative handling—documented explicitly).
     - NUMERIC (12), ITERATION_LIMIT (7), TIME_LIMIT (9), INTERRUPTED (11),
       SUBOPTIMAL (13), etc. -> INDETERMINATE.
     - UNBOUNDED (5) -> INDETERMINATE with formulation-error flag (never STABLE).
  4. Audit of existing codepaths (`eval0_lib.py`, `brickexp/checker.py`, `t1_fixtures.py`)
     recording exact line-level behavior and any gaps against the frozen protocol.

Writes `three_state_verification.json`. Does not modify historical outputs.
"""
from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass

import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
VENDOR = os.path.join(ROOT, 'vendor', 'BrickGPT', 'src')
for p in (VENDOR, ROOT, OUT):
    if p not in sys.path:
        sys.path.insert(0, p)

import gurobipy as gp  # noqa: E402
from brickgpt.data.brick_library import brick_library, dimensions_to_brick_id  # noqa: E402
from brickgpt.data.brick_structure import Brick, BrickStructure  # noqa: E402
import brickgpt.stability_analysis.stability_analysis as official_sa  # noqa: E402
import brickexp.stability_patched as patched_sa  # noqa: E402
from brickexp import checker as brickexp_checker  # noqa: E402
import eval0_lib  # noqa: E402

LINE_RE = re.compile(r'^(\d+)x(\d+) \((\d+),(\d+),(\d+)\)$')


def classify_p_frozen(text: str, tol: float = 1e-6, world_dim: int = 20,
                      grb_params: dict | None = None, time_limit: float | None = None) -> dict:
    """Reference implementation of the P-frozen three-state protocol from FROZEN_PROTOCOL.md."""
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    if not lines:
        return {'verdict': 'INDETERMINATE', 'reason': 'empty_input', 'status': None, 'status_name': None}

    bricks = []
    for i, line in enumerate(lines):
        m = LINE_RE.fullmatch(line)
        if m is None:
            return {'verdict': 'INDETERMINATE', 'reason': f'format_error_line_{i + 1}', 'status': None, 'status_name': None}
        h, w, x, y, z = map(int, m.groups())
        try:
            dimensions_to_brick_id(h, w)
        except ValueError:
            return {'verdict': 'INDETERMINATE', 'reason': f'unsupported_dimensions_{h}x{w}', 'status': None, 'status_name': None}
        bricks.append(Brick(h=h, w=w, x=x, y=y, z=z))

    # Geometry validation BEFORE Gurobi solving (prevents F14 false positives)
    s = BrickStructure([], world_dim=world_dim)
    for i, b in enumerate(bricks):
        if not s.brick_in_bounds(b):
            return {'verdict': 'INDETERMINATE', 'reason': f'out_of_bounds_brick_{i}', 'status': None, 'status_name': None}
        if s.brick_collides(b):
            return {'verdict': 'INDETERMINATE', 'reason': f'collision_brick_{i}', 'status': None, 'status_name': None}
        s.add_brick(b)

    geom = s.to_json()
    captured_status = []
    orig_opt = gp.Model.optimize

    def _cap(self, *a, **k):
        r = orig_opt(self, *a, **k)
        captured_status.append(int(self.Status))
        return r

    gp.Model.optimize = _cap
    try:
        cfg = patched_sa.StabilityConfig(
            world_dimension=(world_dim,) * 3,
            tol=tol,
            lp=False,
            time_limit=time_limit,
            grb_params=grb_params if grb_params is not None else {},
        )
        scores, nv, nc, total_t, solve_t = patched_sa.stability_score(geom, brick_library, cfg)
        st = captured_status[-1] if captured_status else 2
        mx = float(np.max(scores))
        nun = int((scores >= 1.0).sum())
        verdict = 'UNSTABLE' if mx >= 1.0 else 'STABLE'
        return {
            'verdict': verdict,
            'reason': 'optimal_solved',
            'status': st,
            'status_name': eval0_lib.STATUS_NAME.get(st, '?'),
            'max_score': mx,
            'n_unstable_voxels': nun,
            'solver_seconds': round(solve_t, 4),
            'impl': f'p_frozen(tol={tol:g})',
            'tol': tol,
        }
    except RuntimeError as e:
        st = captured_status[-1] if captured_status else None
        sname = eval0_lib.STATUS_NAME.get(st, '?') if st is not None else None
        if st == 3:  # INFEASIBLE: mathematically certified infeasible
            return {
                'verdict': 'UNSTABLE',
                'reason': 'certified_infeasible',
                'status': st,
                'status_name': sname,
                'error': str(e),
                'impl': f'p_frozen(tol={tol:g})',
                'tol': tol,
            }
        if st == 5:  # UNBOUNDED: model/formulation defect, never STABLE
            return {
                'verdict': 'INDETERMINATE',
                'reason': 'unbounded_formulation_defect',
                'formulation_flag': True,
                'status': st,
                'status_name': sname,
                'error': str(e),
                'impl': f'p_frozen(tol={tol:g})',
                'tol': tol,
            }
        # INF_OR_UNBD (4), ITERATION_LIMIT (7), TIME_LIMIT (9), NUMERIC (12), etc.
        return {
            'verdict': 'INDETERMINATE',
            'reason': f'solver_non_optimal_{sname}',
            'status': st,
            'status_name': sname,
            'error': str(e),
            'impl': f'p_frozen(tol={tol:g})',
            'tol': tol,
        }
    finally:
        gp.Model.optimize = orig_opt


def test_real_gurobi_status_triggers() -> dict:
    """Trigger real non-OPTIMAL statuses in Gurobi without mocking Status."""
    # Use F07 (30-brick table) so IterationLimit=1 genuinely hits ITERATION_LIMIT (7)
    from t1_fixtures import FIXTURES
    f07 = next(fx for fx in FIXTURES if fx['id'] == 'F07_table_2layer_top')
    text_f07 = ''.join(f'{h}x{w} ({x},{y},{z})\n' for h, w, x, y, z in f07['bricks'])
    geom_f07 = eval0_lib.norm_geometry(f07['bricks'])

    # 1. Patched with IterationLimit=1 -> real Gurobi status 7 (ITERATION_LIMIT)
    res_iter = classify_p_frozen(text_f07, grb_params={'IterationLimit': 1})

    # 2. Vendor with IterationLimit=1 via monkeypatched Model.optimize setting IterationLimit=1
    orig_opt = gp.Model.optimize
    captured = []

    def _force_iter1(self, *a, **k):
        self.Params.IterationLimit = 1
        r = orig_opt(self, *a, **k)
        captured.append(int(self.Status))
        return r

    gp.Model.optimize = _force_iter1
    try:
        scores_vendor, *_ = official_sa.stability_score(geom_f07, brick_library, official_sa.StabilityConfig())
    finally:
        gp.Model.optimize = orig_opt

    vendor_all_ones = bool(np.array_equal(scores_vendor, np.ones((20, 20, 20))))
    # Downstream BrickGPT._remove_all_bricks_after_first_unstable_brick simulation:
    bs_f07 = BrickStructure(eval0_lib.bricks_from_tuples(f07['bricks']))
    first_unstable_idx = next(
        (i for i, brick in enumerate(bs_f07.bricks) if np.any(scores_vendor[brick.slice] >= 1)),
        -1,
    )

    # 3. Patched with TimeLimit=1e-9 -> real Gurobi status 9 (TIME_LIMIT) or fast OPTIMAL
    res_time = classify_p_frozen(text_f07, time_limit=1e-9)

    return {
        'real_iteration_limit_on_F07': {
            'p_frozen_result': res_iter,
            'vendor_status_code': captured[-1] if captured else None,
            'vendor_status_name': eval0_lib.STATUS_NAME.get(captured[-1], '?') if captured else None,
            'vendor_returned_all_ones': vendor_all_ones,
            'vendor_downstream_first_unstable_brick_idx': first_unstable_idx,
            'vendor_downstream_remaining_bricks_after_rollback': first_unstable_idx if first_unstable_idx >= 0 else len(bs_f07),
        },
        'real_time_limit_1e9_on_F07': res_time,
    }


def test_all_solver_statuses_via_status_injection() -> list[dict]:
    """Verify handling across all relevant Gurobi status codes using a 1-brick valid geometry."""
    text_1 = '2x4 (0,0,0)\n'
    geom_1 = eval0_lib.norm_geometry([(2, 4, 0, 0, 0)])

    statuses_to_test = [
        (2, 'OPTIMAL', 'STABLE'),
        (3, 'INFEASIBLE', 'UNSTABLE'),
        (4, 'INF_OR_UNBD', 'INDETERMINATE'),  # Note: DualReductions=0 needed to disambiguate
        (5, 'UNBOUNDED', 'INDETERMINATE'),
        (7, 'ITERATION_LIMIT', 'INDETERMINATE'),
        (9, 'TIME_LIMIT', 'INDETERMINATE'),
        (11, 'INTERRUPTED', 'INDETERMINATE'),
        (12, 'NUMERIC', 'INDETERMINATE'),
        (13, 'SUBOPTIMAL', 'INDETERMINATE'),
    ]

    class FakeModelProxy:
        def __init__(self, real_model, forced_status):
            self._m = real_model
            self._forced = forced_status

        @property
        def Status(self):
            return self._forced

        def __getattr__(self, item):
            return getattr(self._m, item)

    results = []
    for code, name, expected_p_frozen in statuses_to_test:
        if code == 2:
            # Real OPTIMAL solve (no mocking)
            p_res = classify_p_frozen(text_1)
            v_scores, *_ = official_sa.stability_score(geom_1, brick_library, official_sa.StabilityConfig())
            v_all_ones = bool(np.array_equal(v_scores, np.ones((20, 20, 20))))
            results.append({
                'status_code': code,
                'status_name': name,
                'expected_p_frozen': expected_p_frozen,
                'p_frozen_verdict': p_res['verdict'],
                'p_frozen_reason': p_res['reason'],
                'p_frozen_matches': p_res['verdict'] == expected_p_frozen,
                'vendor_returned_all_ones': v_all_ones,
                'patched_sa_raised': False,
            })
            continue

        # Inject Status property on a lightweight subclass/wrapper? gp.Model.Status is a C property,
        # so we test via patched_sa & official_sa using a monkeypatched gp.Model factory.
        orig_model_cls = gp.Model

        class StatusInjectedModel:
            def __init__(self, *a, **k):
                self._real = orig_model_cls(*a, **k)

            @property
            def Status(self):
                return code

            def optimize(self, *a, **k):
                return self._real.optimize(*a, **k)

            def __getattr__(self, item):
                return getattr(self._real, item)

        gp.Model = StatusInjectedModel
        try:
            v_scores, *_ = official_sa.stability_score(geom_1, brick_library, official_sa.StabilityConfig())
            v_all_ones = bool(np.array_equal(v_scores, np.ones((20, 20, 20))))

            patched_raised = False
            patched_err = None
            try:
                patched_sa.stability_score(geom_1, brick_library, patched_sa.StabilityConfig())
            except RuntimeError as e:
                patched_raised = True
                patched_err = str(e)

            # Also check classify_p_frozen behavior
            # For classify_p_frozen, intercept patched_sa.gp.Model.optimize? Since StatusInjectedModel
            # returns `code` for `.Status`, classify_p_frozen's _cap sees `self.Status == code`!
            # Wait: classify_p_frozen overwrites gp.Model.optimize, so attach optimize to StatusInjectedModel:
            p_res = classify_p_frozen(text_1)
        finally:
            gp.Model = orig_model_cls

        results.append({
            'status_code': code,
            'status_name': name,
            'expected_p_frozen': expected_p_frozen,
            'p_frozen_verdict': p_res['verdict'],
            'p_frozen_reason': p_res['reason'],
            'p_frozen_formulation_flag': p_res.get('formulation_flag', False),
            'p_frozen_matches': p_res['verdict'] == expected_p_frozen,
            'vendor_returned_all_ones': v_all_ones,
            'patched_sa_raised': patched_raised,
            'patched_sa_error': patched_err,
        })
    return results


def test_invalid_geometry_prechecks() -> list[dict]:
    cases = [
        ('empty', '', 'INDETERMINATE'),
        ('bad_format', '2x4 at (0,0,0)\n', 'INDETERMINATE'),
        ('unsupported_size_3x3', '3x3 (0,0,0)\n', 'INDETERMINATE'),
        ('out_of_bounds_x', '2x4 (19,0,0)\n', 'INDETERMINATE'),
        ('out_of_bounds_z', '2x4 (0,0,20)\n', 'INDETERMINATE'),
        ('F14_overlapping_pair', '2x4 (0,0,0)\n2x4 (0,0,0)\n', 'INDETERMINATE'),
        ('partial_overlap', '2x4 (0,0,0)\n2x4 (1,0,0)\n', 'INDETERMINATE'),
    ]
    out = []
    for name, txt, exp in cases:
        p_res = classify_p_frozen(txt)
        chk_res = brickexp_checker.check(txt, use_gurobi=False)
        out.append({
            'case': name,
            'expected_p_frozen': exp,
            'p_frozen_verdict': p_res['verdict'],
            'p_frozen_reason': p_res['reason'],
            'p_frozen_matches': p_res['verdict'] == exp,
            'brickexp_checker_ok': chk_res.ok,
            'brickexp_checker_failure': chk_res.failure,
        })
    return out


def main():
    report = {
        'real_gurobi_triggers': test_real_gurobi_status_triggers(),
        'status_injection_matrix': test_all_solver_statuses_via_status_injection(),
        'invalid_geometry_prechecks': test_invalid_geometry_prechecks(),
        'code_audit_findings': {
            'vendor_stability_analysis.py': {
                'lines_472_474': 'Returns np.ones(world_dim) for ALL model.Status != OPTIMAL without distinguishing INFEASIBLE, INF_OR_UNBD, UNBOUNDED, ITERATION_LIMIT, TIME_LIMIT, NUMERIC.',
                'downstream_brickgpt.py_lines_365_375': 'np.ones causes scores[brick.slice] >= 1 at brick index 0, truncating bricks[:0] (wiping entire structure) and consuming one max_regenerations budget.',
                'brick_structure.py_lines_197_204': 'BrickStructure.stability_scores() raises ValueError on collisions and out-of-bounds, but BrickStructure([]) returns np.zeros -> is_stable() == True for empty structure.',
            },
            'brickexp_stability_patched.py': {
                'lines_497_499': 'Raises RuntimeError(f"Gurobi status {model.Status}") for any non-OPTIMAL status; line 499 np.ones fallback is unreachable dead code.',
                'distinction_gap': 'Does not distinguish certified INFEASIBLE (3) from NUMERIC (12)/ITERATION_LIMIT (7)/TIME_LIMIT (9)/UNBOUNDED (5) by itself; callers must inspect status.',
            },
            'brickexp_checker.py': {
                'lines_132_135': 'Uses grb_params={"NumericFocus": 3} and time_limit=120 by default (differs from FROZEN_PROTOCOL defaults grb_params={}, time_limit=None).',
                'lines_147_168': 'Rejects format, out_of_bounds, collision, and floating BEFORE calling Gurobi.',
                'lines_176_178': 'Catches all Exceptions from gurobi_scores and returns failure="checker_error" (does not classify INFEASIBLE as unstable).',
            },
            'eval0_lib.py': {
                'line_109_bug': 'run_official sets INDETERMINATE only for status in (7, 9, 11, 12), which misclassifies UNBOUNDED (5) and other non-optimal codes (1, 6, 8, 10, 13, etc.) as UNSTABLE.',
                'line_139_143_gap': 'run_patched maps all Exceptions (including status 3 INFEASIBLE) to INDETERMINATE.',
                'precheck_gap': 'run_official and run_patched call stability_score() directly without collision/bounds/empty prechecks, causing F14_overlapping_pair to return STABLE in fixture_results.tsv.',
            },
            't1_fixtures.py': {
                'F13_empty_bug': 'Special-cases empty structure without setting official_tol0, causing agreement=DISAGREE in fixture_results.tsv despite both official and patched returning INDETERMINATE.',
                'F14_overlapping_pair_bug': 'Calls diagnose() without prechecking collisions, producing official=STABLE, patched=STABLE, matches_reading=invariant_FAIL in fixture_results.tsv.',
            },
        },
    }
    out_path = os.path.join(OUT, 'three_state_verification.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f'Wrote {out_path}', flush=True)
    print('Real IterationLimit trigger:', json.dumps(report['real_gurobi_triggers']['real_iteration_limit_on_F07'], indent=1))
    print('All status injection tests passed:', all(x['p_frozen_matches'] for x in report['status_injection_matrix']))
    print('All invalid geometry tests passed:', all(x['p_frozen_matches'] for x in report['invalid_geometry_prechecks']))


if __name__ == '__main__':
    main()
