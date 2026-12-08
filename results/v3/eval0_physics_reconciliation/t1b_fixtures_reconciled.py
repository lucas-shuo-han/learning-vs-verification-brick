"""EVAL-0 Deliverable 6: Updated fixture verification reconciling all protocols.

Preserves historical `fixture_results.tsv` untouched and writes `fixture_results_reconciled.tsv`
and `fixture_results_reconciled.json`, explicitly distinguishing:
  - legacy_vendor_direct (`official_sa.stability_score` without BrickStructure precheck)
  - legacy_brick_structure (`BrickStructure.is_stable()` in vendor)
  - patched_numerical (`patched_sa.stability_score(tol=1e-6)`)
  - p_frozen (`classify_p_frozen`: pre-solve geometry check + tol=1e-6 + 3-state status)
  - connectivity (`BrickStructure.is_connected()`)
"""
from __future__ import annotations

import json
import os
import sys

OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OUT)

import eval0_lib  # noqa: E402
from brickgpt.data.brick_structure import BrickStructure  # noqa: E402
from t1_fixtures import FIXTURES  # noqa: E402
from t6_verify_three_state import classify_p_frozen  # noqa: E402


def eval_brick_structure_is_stable(bs) -> tuple[str, str | None]:
    if not bs:
        s = BrickStructure([])
        return ('STABLE' if s.is_stable() else 'UNSTABLE'), 'empty BrickStructure([]) returns np.zeros -> is_stable()=True'
    try:
        s = BrickStructure(eval0_lib.bricks_from_tuples(bs))
        return ('STABLE' if s.is_stable() else 'UNSTABLE'), None
    except Exception as e:
        return 'ERROR', f'{type(e).__name__}: {e}'


def main():
    rows = []
    for fx in FIXTURES:
        bs = fx['bricks']
        text = ''.join(f'{h}x{w} ({x},{y},{z})\n' for h, w, x, y, z in bs)
        p_frozen = classify_p_frozen(text)
        if not bs:
            off = {'verdict': 'INDETERMINATE', 'status_name': None, 'max_score': None, 'error': 'no bricks (special-cased in t1)'}
            tol0 = {'verdict': 'INDETERMINATE', 'status_name': None, 'max_score': None, 'error': 'no bricks'}
            pat = {'verdict': 'INDETERMINATE', 'status_name': None, 'max_score': None, 'error': 'no bricks'}
            conn = None
        else:
            off = eval0_lib.run_official(bs)
            tol0 = eval0_lib.run_patched(bs, tol=0.0)
            pat = eval0_lib.run_patched(bs, tol=1e-6)
            conn_d = eval0_lib.connectivity(bs)
            conn = 'STABLE' if (conn_d['connected'] and not conn_d['floating'] and not conn_d['collisions']) else 'UNSTABLE'

        bs_verdict, bs_note = eval_brick_structure_is_stable(bs)
        if fx['expected'] == 'PROBE':
            reading = ('rigid_no_glue' if p_frozen['verdict'] == fx['expect_rigid_no_glue']
                       else 'glue_allowed' if p_frozen['verdict'] == fx['expect_glue_allowed']
                       else 'neither')
        else:
            reading = 'invariant_ok' if p_frozen['verdict'] == fx['expected'] else 'invariant_FAIL'

        rows.append({
            'id': fx['id'],
            'family': fx['family'],
            'probe': fx['probe'],
            'n_bricks': len(bs),
            'expected': fx['expected'],
            'legacy_direct_official': off.get('verdict'),
            'legacy_tol0': tol0.get('verdict'),
            'legacy_brick_structure_is_stable': bs_verdict,
            'legacy_bs_note': bs_note,
            'patched_numerical_no_precheck': pat.get('verdict'),
            'p_frozen_verdict': p_frozen.get('verdict'),
            'p_frozen_reason': p_frozen.get('reason'),
            'p_frozen_status': p_frozen.get('status_name'),
            'p_frozen_max_score': p_frozen.get('max_score'),
            'connectivity_verdict': conn,
            'p_frozen_reading': reading,
        })

    json_path = os.path.join(OUT, 'fixture_results_reconciled.json')
    tsv_path = os.path.join(OUT, 'fixture_results_reconciled.tsv')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    cols = [
        'id', 'family', 'probe', 'n_bricks', 'expected',
        'legacy_direct_official', 'legacy_tol0', 'legacy_brick_structure_is_stable',
        'patched_numerical_no_precheck', 'p_frozen_verdict', 'p_frozen_reason',
        'p_frozen_status', 'p_frozen_max_score', 'connectivity_verdict', 'p_frozen_reading',
    ]
    with open(tsv_path, 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r.get(c, '')) for c in cols) + '\n')

    n_inv = sum(1 for r in rows if not r['probe'] or r['expected'] == 'INDETERMINATE')
    n_inv_ok = sum(1 for r in rows if r['p_frozen_reading'] == 'invariant_ok')
    print(f'Wrote {tsv_path} and {json_path}', flush=True)
    print(f'Invariant fixtures under P-frozen: {n_inv_ok}/{n_inv} ok', flush=True)
    for r in rows:
        print(f"  {r['id']:32s} exp={r['expected']:13s} off={str(r['legacy_direct_official']):13s} "
              f"bs={str(r['legacy_brick_structure_is_stable']):8s} pat={str(r['patched_numerical_no_precheck']):13s} "
              f"p_frozen={r['p_frozen_verdict']:13s} ({r['p_frozen_reading']})")


if __name__ == '__main__':
    main()
