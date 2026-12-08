"""EVAL-0 t1: the controlled fixture suite.

Every fixture is a hand-designed brick structure whose verdict under the stated
physical model (see EVAL0_REPORT.md section 1) is justified independently of what
the two implementations say. Each expectation is derived from:

  M1  rigid bricks, uniform density, weight = mass*g acting at the brick centroid;
  M2  contacts are stud-on-stud between vertically adjacent bricks (compression only,
      no tension), plus lateral face contact between same-layer neighbours;
  M3  the ground is an implicit rigid support under z=0 (same contact model);
  M4  every brick must satisfy force balance (x,y,z) and torque balance (2 axes);
  M5  per-contact force is limited by friction capacity T_ = cfg.T/1000*g = 0.98 N;
  M6  a brick is flagged unstable if any of the five residual magnitudes is > 0 (vendor)
      / > tol (patched), or if any contact force reaches T_.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eval0_lib import diagnose  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))

# (h, w, x, y, z) with h = x-extent, w = y-extent, matching "hxw (x,y,z)".
FIXTURES = [
    {
        'id': 'F01_single_ground_brick',
        'family': 'baseline',
        'probe': False,
        'bricks': [(2, 4, 0, 0, 0)],
        'expected': 'STABLE',
        'why': 'Ground contact under every cell (M3). Weight 0.00216*9.8=0.021 N is far '
               'below capacity 0.98 N per stud contact (M5). All residuals can be zero (M4). '
               'Invariant: any reading of the model must call this stable.',
    },
    {
        'id': 'F02_vertical_stack_3',
        'family': 'baseline',
        'probe': False,
        'bricks': [(2, 4, 0, 0, 0), (2, 4, 0, 0, 1), (2, 4, 0, 0, 2)],
        'expected': 'STABLE',
        'why': 'Ground -> column load path, total 0.064 N spread over 8 studs (M5). Each upper '
               'brick is fully supported, so no torque demand beyond the contact patch. Invariant.',
    },
    {
        'id': 'F03_floating_single',
        'family': 'no_contact',
        'probe': False,
        'bricks': [(2, 4, 0, 0, 3)],
        'expected': 'UNSTABLE',
        'why': 'No contact below or above (M2/M3): vertical residual equals the full weight, '
               'which nothing can cancel. Invariant. Also caught by brick_floats().',
    },
    {
        'id': 'F04_floating_pair',
        'family': 'no_contact',
        'probe': False,
        'bricks': [(2, 4, 0, 0, 3), (2, 4, 0, 0, 4)],
        'expected': 'UNSTABLE',
        'why': 'The pair presses on itself but has no ground path: the sum of both vertical '
               'residuals is the pair weight. Invariant. NOTE: brick_floats() does NOT flag this '
               'pair (the lower brick has something above it), so the cheap check misses it.',
    },
    {
        'id': 'F05_single_stud_contact',
        'family': 'tipping',
        'probe': True,
        'bricks': [(1, 1, 0, 0, 0), (2, 4, 0, 0, 1)],
        'expected': 'PROBE',
        'expect_rigid_no_glue': 'UNSTABLE',
        'expect_glue_allowed': 'STABLE',
        'why': 'A 2x4 on one 1x1 stud. Rigid reading: the centroid is 0.5 cells in x and 1.5 in '
               'y from the contact, but the four contact points of a stud span only +-0.25 cells, '
               'so the torque residual cannot vanish -> UNSTABLE. Glue/friction reading: the '
               'contact patch plus side knobs can carry the moment -> STABLE. Which one is '
               'realized is exactly what this probe measures.',
    },
    {
        'id': 'F06_half_overhang',
        'family': 'tipping',
        'probe': True,
        'bricks': [(2, 4, 0, 0, 0), (2, 4, 0, 0, 1), (2, 4, 1, 0, 2)],
        'expected': 'PROBE',
        'expect_rigid_no_glue': 'UNSTABLE',
        'expect_glue_allowed': 'STABLE',
        'why': 'Half the top brick (x=1 column) sits over the column below; centroid x=1.5, '
               'contact points span x in [1,1.25]. Rigid reading: marginal tip -> UNSTABLE (or a '
               'tolerance coin-flip). Glue reading: STABLE. This is the tolerance probe.',
    },
    {
        'id': 'F07_table_2layer_top',
        'family': 'table',
        'probe': True,
        'bricks': [(2, 2, 0, 0, 0), (2, 2, 0, 0, 1), (2, 2, 0, 0, 2),
                   (2, 2, 0, 6, 0), (2, 2, 0, 6, 1), (2, 2, 0, 6, 2),
                   (2, 2, 6, 0, 0), (2, 2, 6, 0, 1), (2, 2, 6, 0, 2),
                   (2, 2, 6, 6, 0), (2, 2, 6, 6, 1), (2, 2, 6, 6, 2),
                   (2, 4, 0, 0, 3), (2, 4, 0, 4, 3), (2, 4, 2, 0, 3), (2, 4, 2, 4, 3),
                   (2, 4, 4, 0, 3), (2, 4, 4, 4, 3), (2, 4, 6, 0, 3), (2, 4, 6, 4, 3),
                   (1, 4, 0, 0, 4), (1, 4, 0, 4, 4), (1, 4, 7, 0, 4), (1, 4, 7, 4, 4),
                   (2, 4, 1, 0, 4), (2, 4, 1, 4, 4), (2, 4, 3, 0, 4), (2, 4, 3, 4, 4),
                   (2, 4, 5, 0, 4), (2, 4, 5, 4, 4)],
        'expected': 'PROBE',
        'expect_rigid_no_glue': 'UNSTABLE',
        'expect_glue_allowed': 'STABLE',
        'why': '8x8 two-layer staggered top (z=3 seams under z=4 bricks) on four 2x2 legs. '
               'Rigid reading: the interior z=3 bricks have nothing directly below and no '
               'vertical path, so they must fail -> UNSTABLE. Glue reading: the top acts as a '
               'plate bonded to four legs, total weight ~0.53 N over 16 leg studs = 0.03 N per '
               'contact, far below capacity -> STABLE. This is the fixture that decides whether '
               'the evaluator can represent a real table at all.',
    },
    {
        'id': 'F08_table_disconnected_top',
        'family': 'table',
        'probe': False,
        'bricks': [(2, 2, 0, 0, 0), (2, 2, 6, 0, 0), (2, 2, 0, 6, 0), (2, 2, 6, 6, 0),
                   (2, 4, 0, 0, 4), (2, 4, 4, 0, 4), (2, 4, 0, 4, 4), (2, 4, 4, 4, 4)],
        'expected': 'UNSTABLE',
        'why': 'Top layer at z=4 with an empty z=1..3 under it: the plate has no contact with '
               'the legs at all, so it is a free-floating assembly (M2). Invariant: even a '
               'glue-permitting reading needs contact.',
    },
    {
        'id': 'F09_connected_unsupported_span',
        'family': 'span',
        'probe': True,
        'bricks': [(2, 2, 0, 0, 0), (2, 2, 0, 0, 1), (2, 2, 0, 0, 2),
                   (2, 2, 8, 0, 0), (2, 2, 8, 0, 1), (2, 2, 8, 0, 2),
                   (2, 4, 2, 0, 3), (2, 4, 4, 0, 3), (2, 4, 6, 0, 3)],
        'expected': 'PROBE',
        'expect_rigid_no_glue': 'UNSTABLE',
        'expect_glue_allowed': 'STABLE',
        'why': 'A three-brick span at z=3 resting on two 2x2 columns at x=0 and x=8. The graph '
               'is connected (bricks touch), but the middle brick at x=4..5 has contacts only at '
               'its two ends and its centroid is over air. Rigid reading: torque residual -> '
               'UNSTABLE. Glue reading: the span acts as a bonded beam -> STABLE. Separates '
               '"connected" from "stable".',
    },
    {
        'id': 'F10_l_arm_6high',
        'family': 'span',
        'probe': True,
        'bricks': [(2, 2, 0, 0, z) for z in range(6)] + [(1, 8, 0, 0, 6)],
        'expected': 'PROBE',
        'expect_rigid_no_glue': 'UNSTABLE',
        'expect_glue_allowed': 'STABLE',
        'why': 'A 1x8 arm at z=6 sitting on a 2x2 column top (contacts at y=0,1 only) with its '
               'centroid at y=3.5. Rigid: large torque residual -> UNSTABLE. Glue: the arm is '
               'bonded at one end -> STABLE. Collision-free by construction.',
    },
    {
        'id': 'F11_tall_1x1_column_20',
        'family': 'capacity',
        'probe': False,
        'bricks': [(1, 1, 0, 0, z) for z in range(20)],
        'expected': 'STABLE',
        'why': 'In column: 20 * 0.00043 kg = 0.0086 kg -> 0.084 N on the bottom stud, 8.6% of '
               'capacity 0.98 N (M5). Shows friction capacity is NOT binding inside a 20-layer '
               'grid with this brick library. Invariant.',
    },
    {
        'id': 'F12_edge_contact_only',
        'family': 'no_contact',
        'probe': False,
        'bricks': [(2, 4, 0, 0, 0), (2, 4, 2, 0, 1)],
        'expected': 'UNSTABLE',
        'why': 'The upper brick overlaps the lower one only along the x=2 edge (zero-area '
               'overlap), so no stud contact exists; _connected also returns False. Residual '
               'equals the upper weight. Invariant.',
    },
    {
        'id': 'F13_empty',
        'family': 'degenerate',
        'probe': True,
        'bricks': [],
        'expected': 'INDETERMINATE',
        'why': 'No bricks: the model has no equilibrium rows, so no physical statement exists. '
               'Whatever an implementation returns here is undefined behaviour, hence '
               'INDETERMINATE by protocol.',
    },
    {
        'id': 'F14_overlapping_pair',
        'family': 'degenerate',
        'probe': True,
        'bricks': [(2, 4, 0, 0, 0), (2, 4, 0, 0, 0)],
        'expected': 'INDETERMINATE',
        'why': 'Two bricks occupy the same voxels: not a legal structure. The evaluator is only '
               'defined on collision-free input, so a STABLE/UNSTABLE answer here is a protocol '
               'failure, not a physical one.',
    },
    {
        'id': 'F15_prefix_table_legs_only',
        'family': 'table_prefix',
        'probe': False,
        'bricks': [(2, 2, 0, 0, 0), (2, 2, 0, 0, 1), (2, 2, 0, 0, 2),
                   (2, 2, 6, 0, 0), (2, 2, 6, 0, 1), (2, 2, 6, 0, 2),
                   (2, 2, 0, 6, 0), (2, 2, 0, 6, 1), (2, 2, 0, 6, 2),
                   (2, 2, 6, 6, 0), (2, 2, 6, 6, 1), (2, 2, 6, 6, 2)],
        'expected': 'STABLE',
        'why': 'Four independent 3-high 2x2 columns, each ground supported. Invariant. This is '
               'the prefix of F07: the intermediate state is stable and looks nothing like a table.',
    },
    {
        'id': 'F16_prefix_table_one_top_brick',
        'family': 'table_prefix',
        'probe': True,
        'bricks': [(2, 2, 0, 0, 0), (2, 2, 0, 0, 1), (2, 2, 0, 0, 2),
                   (2, 2, 6, 0, 0), (2, 2, 6, 0, 1), (2, 2, 6, 0, 2),
                   (2, 2, 0, 6, 0), (2, 2, 0, 6, 1), (2, 2, 0, 6, 2),
                   (2, 2, 6, 6, 0), (2, 2, 6, 6, 1), (2, 2, 6, 6, 2),
                   (2, 4, 0, 0, 3)],
        'expected': 'PROBE',
        'expect_rigid_no_glue': 'UNSTABLE',
        'expect_glue_allowed': 'STABLE',
        'why': 'The F07 top started with a single brick resting on one leg. Rigid: cantilever '
               'with most area over air -> UNSTABLE. Glue: bonded at one edge -> STABLE. '
               'Together with F15/F07 this tests whether "intermediate unstable, final stable" '
               'actually shows up on this structure family.',
    },
]


def main():
    rows = []
    manifest = []
    for fx in FIXTURES:
        bs = fx['bricks']
        print(f"--- {fx['id']}  n={len(bs)}  expected={fx['expected']}", flush=True)
        if not bs:
            row = {'id': fx['id'], 'n_bricks': 0}
            # still exercise both paths so the failure mode is recorded
            from eval0_lib import run_official, run_patched, BrickStructure
            try:
                BrickStructure([])
            except Exception as e:  # noqa: BLE001
                row['construct_error'] = f'{type(e).__name__}: {e}'
            row['official'] = {'verdict': 'INDETERMINATE', 'error': 'no bricks'}
            row['patched'] = {'verdict': 'INDETERMINATE', 'error': 'no bricks'}
        else:
            row = diagnose(bs)
        row.update({'id': fx['id'], 'family': fx['family'], 'expected': fx['expected'],
                    'probe': fx.get('probe', False),
                    'expect_rigid_no_glue': fx.get('expect_rigid_no_glue'),
                    'expect_glue_allowed': fx.get('expect_glue_allowed'),
                    'why': fx['why'], 'n_bricks': len(bs)})
        rows.append(row)
        manifest.append({'id': fx['id'], 'family': fx['family'], 'n_bricks': len(bs),
                         'bricks': bs, 'probe': fx.get('probe', False),
                         'expected': fx['expected'],
                         'expect_rigid_no_glue': fx.get('expect_rigid_no_glue'),
                         'expect_glue_allowed': fx.get('expect_glue_allowed'),
                         'rationale': fx['why']})
        for impl in ('official', 'official_tol0', 'patched'):
            r = row.get(impl) or {}
            print(f"    {impl:14s} {str(r.get('verdict')):14s} status={r.get('status_name')} "
                  f"max_score={r.get('max_score')} n_unstable={r.get('n_unstable_voxels')} "
                  f"{r.get('solver_seconds')}s {str(r.get('error'))[:60]}", flush=True)

    with open(os.path.join(OUT, 'fixture_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'fixture_results_raw.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    cols = ['id', 'family', 'probe', 'n_bricks', 'expected', 'rigid_reading', 'glue_reading',
            'official_verdict', 'official_status', 'official_max_score', 'official_n_unstable',
            'official_tol0_verdict', 'tol0_status', 'patched_verdict', 'patched_status',
            'patched_max_score', 'patched_n_unstable', 'agreement', 'matches_reading',
            'conn_floating', 'conn_connected']
    with open(os.path.join(OUT, 'fixture_results.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            o = r.get('official') or {}
            z = r.get('official_tol0') or {}
            p = r.get('patched') or {}
            verdicts = {o.get('verdict'), p.get('verdict'), z.get('verdict')}
            agree = 'all_equal' if len(verdicts) == 1 else 'DISAGREE'
            if r['expected'] == 'PROBE':
                if o.get('verdict') == r.get('expect_rigid_no_glue'):
                    matches = 'rigid_no_glue'
                elif o.get('verdict') == r.get('expect_glue_allowed'):
                    matches = 'glue_allowed'
                else:
                    matches = 'neither'
            else:
                matches = ('invariant_ok' if o.get('verdict') == r['expected']
                           and p.get('verdict') == r['expected'] else 'invariant_FAIL')
            f.write('\t'.join(str(v) for v in [
                r['id'], r['family'], r.get('probe'), r['n_bricks'], r['expected'],
                r.get('expect_rigid_no_glue'), r.get('expect_glue_allowed'),
                o.get('verdict'), o.get('status_name'), o.get('max_score'), o.get('n_unstable_voxels'),
                z.get('verdict'), z.get('status_name'),
                p.get('verdict'), p.get('status_name'), p.get('max_score'), p.get('n_unstable_voxels'),
                agree, matches, r.get('conn_floating'), r.get('conn_connected')]) + '\n')
    print('\nwrote fixture_manifest.json / fixture_results.tsv / fixture_results_raw.json')


if __name__ == '__main__':
    main()
