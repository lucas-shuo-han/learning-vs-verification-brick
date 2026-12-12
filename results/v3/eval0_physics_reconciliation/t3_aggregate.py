"""EVAL-0 t3: aggregate the 200-structure run, build the atlas, and run a tolerance
sweep on a documented subsample of disagreements.

The sweep answers the only remaining mechanism question: are official/patched
disagreements caused by the exact `> 0` residual test meeting gurobipy 14's
floating-point residues (tol hypothesis), or by something else? We re-solve the
same geometry at several residual tolerances and record where the verdict flips.
"""
import glob
import json
import os
import sys
from collections import Counter, defaultdict

OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OUT)
ATLAS = os.path.join(OUT, 'discrepancy_atlas')
os.makedirs(ATLAS, exist_ok=True)
SWEEP_N = 0
TOLS = [0.0, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4]


def load_rows():
    rows = []
    for line in open(os.path.join(OUT, 'reference_200_raw.jsonl'), encoding='utf-8'):
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    rows.sort(key=lambda r: r['idx'])
    return rows


def rate(a, b):
    n = len(a)
    return round(sum(1 for x, y in zip(a, b) if x == y) / n, 4) if n else None


def main():
    rows = load_rows()
    print('rows:', len(rows), flush=True)
    assert len({r['structure_id'] for r in rows}) == len(rows), 'duplicate rows'

    cols = list(rows[0].keys())
    with open(os.path.join(OUT, 'reference_200_results.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r.get(c, '')) for c in cols) + '\n')

    off = [r['official_verdict'] for r in rows]
    pat = [r['patched_verdict'] for r in rows]
    pairs = Counter(zip(off, pat))
    agree = {
        'n': len(rows),
        'sampling': 'stratified by category, 200 of 4785 test structures (t2b docstring)',
        'official_vs_patched': {
            'agreement': rate(off, pat),
            'matrix': {f'official={a}|patched={b}': c for (a, b), c in pairs.items()},
        },
        'verdict_distribution': {'official': dict(Counter(off)), 'patched': dict(Counter(pat))},
        'status_distribution': {'official': dict(Counter(r['official_status'] for r in rows)),
                                'patched': dict(Counter(r['patched_status'] for r in rows))},
        'input_legality': {
            'with_collisions': sum(1 for r in rows if r['conn_collisions']),
            'with_floating': sum(1 for r in rows if r['conn_floating']),
            'roundtrip_failures': sum(1 for r in rows if not r['roundtrip_ok']),
            'connected': sum(1 for r in rows if r['conn_connected']),
        },
        'by_category': {}, 'by_brick_bucket': {}, 'by_height_bucket': {},
    }
    for cat in sorted({r['category'] for r in rows}):
        sub = [r for r in rows if r['category'] == cat]
        agree['by_category'][cat] = {
            'n': len(sub),
            'official_stable': sum(1 for r in sub if r['official_verdict'] == 'STABLE'),
            'patched_stable': sum(1 for r in sub if r['patched_verdict'] == 'STABLE'),
            'disagree': sum(1 for r in sub if r['official_verdict'] != r['patched_verdict']),
        }
    for lo, hi in [(0, 50), (50, 100), (100, 150), (150, 200), (200, 300), (300, 500)]:
        sub = [r for r in rows if lo <= (r['n_bricks'] or 0) < hi]
        if sub:
            agree['by_brick_bucket'][f'{lo}-{hi}'] = {
                'n': len(sub),
                'official_stable': sum(1 for r in sub if r['official_verdict'] == 'STABLE'),
                'patched_stable': sum(1 for r in sub if r['patched_verdict'] == 'STABLE'),
                'disagree': sum(1 for r in sub if r['official_verdict'] != r['patched_verdict']),
            }
    for lo, hi in [(1, 4), (4, 8), (8, 12), (12, 19), (19, 21)]:
        sub = [r for r in rows if lo <= (r['height'] or 0) < hi]
        if sub:
            agree['by_height_bucket'][f'{lo}-{hi}'] = {
                'n': len(sub),
                'official_stable': sum(1 for r in sub if r['official_verdict'] == 'STABLE'),
                'patched_stable': sum(1 for r in sub if r['patched_verdict'] == 'STABLE'),
                'disagree': sum(1 for r in sub if r['official_verdict'] != r['patched_verdict']),
            }

    # ---- atlas ---------------------------------------------------------------
    dis = [r for r in rows if r['official_verdict'] != r['patched_verdict']]
    with open(os.path.join(ATLAS, 'disagreements.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(['idx', 'category', 'structure_id', 'n_bricks', 'height',
                           'official_verdict', 'official_max_score', 'official_n_unstable',
                           'patched_verdict', 'patched_max_score', 'patched_n_unstable',
                           'official_seconds', 'patched_seconds']) + '\n')
        for r in dis:
            f.write('\t'.join(str(r.get(c, '')) for c in
                              ['idx', 'category', 'structure_id', 'n_bricks', 'height',
                               'official_verdict', 'official_max_score', 'official_n_unstable',
                               'patched_verdict', 'patched_max_score', 'patched_n_unstable',
                               'official_seconds', 'patched_seconds']) + '\n')
    agree['n_disagreements'] = len(dis)

    # ---- tolerance sweep on a documented subsample ---------------------------
    sweep = []
    sample = sorted(dis, key=lambda r: (r['n_bricks'] or 0))[:SWEEP_N]
    if sample:
        from eval0_lib import parse, run_patched
        import pyarrow as pa
        base = os.path.join((__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + ""),
                            'data', 'hf_cache', 'AvaLovelace___stable_text2_brick')
        txt = {}
        for dirpath, _d, files in os.walk(base):
            for fn in files:
                if fn == 'stable_text2_brick-test.arrow':
                    tbl = pa.ipc.open_stream(pa.memory_map(os.path.join(dirpath, fn))).read_all()
                    for r in tbl.select(['structure_id', 'bricks']).to_pylist():
                        txt[r['structure_id']] = r['bricks']
        for r in sample:
            bs = parse(txt[r['structure_id']])
            rec = {'structure_id': r['structure_id'], 'category': r['category'],
                   'n_bricks': len(bs), 'sweep': {}}
            for tol in TOLS:
                out = run_patched(bs, tol=tol)
                rec['sweep'][f'{tol:g}'] = {
                    'verdict': out.get('verdict'), 'max_score': out.get('max_score'),
                    'n_unstable': out.get('n_unstable_voxels'), 'status': out.get('status_name')}
            lp = run_patched(bs, tol=1e-6, lp=True)
            rec['lp_reformulation'] = {'verdict': lp.get('verdict'), 'max_score': lp.get('max_score'),
                                       'seconds': lp.get('wall_seconds')}
            flip = next((t for t in TOLS if rec['sweep'][f'{t:g}']['verdict'] == 'STABLE'), None)
            rec['flips_to_stable_at_tol'] = flip
            sweep.append(rec)
            print(f"{r['structure_id'][:8]} n={len(bs)} flip_tol={flip} "
                  f"max@0={rec['sweep']['0']['max_score']} lp={lp.get('verdict')}", flush=True)
    with open(os.path.join(OUT, 'tolerance_sweep.json'), 'w', encoding='utf-8') as f:
        json.dump({'tols': TOLS, 'subsample_rule': f'smallest {SWEEP_N} disagreement structures',
                   'cases': sweep}, f, ensure_ascii=False, indent=1)
    agree['tolerance_sweep'] = {
        'n_cases': len(sweep),
        'flips': {str(c['flips_to_stable_at_tol']): sum(
            1 for x in sweep if str(x['flips_to_stable_at_tol']) == str(c['flips_to_stable_at_tol']))
            for c in sweep},
        'lp_matches_patched': sum(1 for c in sweep
                                  if c['lp_reformulation']['verdict'] == c['sweep']['1e-06']['verdict']),
    }

    with open(os.path.join(OUT, 'evaluator_agreement.json'), 'w', encoding='utf-8') as f:
        json.dump(agree, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'solver_status_audit.json'), 'w', encoding='utf-8') as f:
        json.dump({'counts': {'official': dict(Counter(r['official_status'] for r in rows)),
                             'patched': dict(Counter(r['patched_status'] for r in rows))},
                   'non_optimal': [{'structure_id': r['structure_id'], 'impl': k,
                                    'status': r[f'{k}_status'], 'error': r.get(f'{k}_error')}
                                   for r in rows for k in ('official', 'patched')
                                   if r.get(f'{k}_status') not in ('OPTIMAL', None)],
                   'note': 'a non-OPTIMAL status is INDETERMINATE by protocol, never STABLE'},
                  f, ensure_ascii=False, indent=1)
    print('\n' + json.dumps({k: v for k, v in agree.items()
                             if k not in ('by_category',)}, ensure_ascii=False, indent=1), flush=True)


if __name__ == '__main__':
    main()
