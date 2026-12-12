"""EVAL-0 t2: reconcile the two local implementations on 200 reference structures.

Sampling (deterministic, stratified by category):
  for each of the 21 ModelNet categories, n_c = max(4, round(200 * share_c));
  within a category sort by structure_id and take n_c values at evenly spaced ranks
  (rank = floor((i + 0.5) * N_c / n_c)); finally trim/pad to exactly 200 by dropping
  the extra picks from the largest categories. The same rule is re-derivable from the
  dataset alone, so the sample is reproducible without this script's state.
"""
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eval0_lib import diagnose_light, parse  # noqa: E402

import pyarrow as pa  # noqa: E402

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
BASE = os.path.join(ROOT, 'data', 'hf_cache', 'AvaLovelace___stable_text2_brick')
OUT = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.join(OUT, 'discrepancy_atlas')
os.makedirs(ATLAS, exist_ok=True)
TARGET_N = 200

CAT = {
    '04379243': 'table', '03001627': 'chair', '02958343': 'car', '04256520': 'sofa',
    '04530566': 'vessel', '02828884': 'bench', '02924116': 'bus', '03467517': 'guitar',
    '02876657': 'bottle', '04468005': 'train', '02871439': 'bookshelf', '03593526': 'jar',
    '03991062': 'pot', '02818832': 'bed', '03797390': 'mug', '03928116': 'piano',
    '04460130': 'tower', '02880940': 'bowl', '02801938': 'basket', '02942699': 'camera',
    '02843684': 'birdhouse',
}


def load_split(split: str = 'test'):
    for dirpath, _d, files in os.walk(BASE):
        for fn in files:
            if fn == 'stable_text2_brick-test.arrow':
                tbl = pa.ipc.open_stream(pa.memory_map(os.path.join(dirpath, fn))).read_all()
                return tbl.select(['structure_id', 'object_id', 'category_id', 'captions',
                                   'bricks']).to_pylist()
    raise SystemExit('test shard not found')


def allocate(counts: dict[str, int], total: int) -> dict[str, int]:
    n_all = sum(counts.values())
    alloc = {c: max(4, round(total * n / n_all)) for c, n in counts.items()}
    # trim or pad to exactly `total`, largest categories first
    order = sorted(counts, key=lambda c: -counts[c])
    i = 0
    while sum(alloc.values()) > total:
        c = order[i % len(order)]
        if alloc[c] > 4:
            alloc[c] -= 1
        i += 1
    i = 0
    while sum(alloc.values()) < total:
        c = order[i % len(order)]
        if alloc[c] < counts[c]:
            alloc[c] += 1
        i += 1
    return alloc


def main():
    rows = load_split()
    print('test split:', len(rows), flush=True)
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[CAT.get(r['category_id'], r['category_id'])].append(r)
    for c in by_cat:
        by_cat[c].sort(key=lambda r: r['structure_id'])
    counts = {c: len(v) for c, v in by_cat.items()}
    alloc = allocate(counts, TARGET_N)
    print('allocation:', json.dumps(alloc, sort_keys=True), flush=True)
    print('sum:', sum(alloc.values()), flush=True)

    sample = []
    for cat, n_c in sorted(alloc.items()):
        lst = by_cat[cat]
        N = len(lst)
        ranks = [int((i + 0.5) * N / n_c) for i in range(n_c)]
        ranks = [min(r, N - 1) for r in ranks]
        seen = set()
        for rk in ranks:
            if rk in seen:
                continue
            seen.add(rk)
            sample.append((cat, lst[rk]))
    print('sampled:', len(sample), flush=True)

    results = []
    status_audit = []
    for k, (cat, r) in enumerate(sample, 1):
        bs = parse(r['bricks'])
        row = diagnose_light(bs)
        rec = {
            'idx': k,
            'structure_id': r['structure_id'],
            'object_id': r['object_id'],
            'category': cat,
            'category_id': r['category_id'],
            'split': 'test',
            'n_bricks': len(bs),
            'height': (max(b[4] for b in bs) + 1) if bs else 0,
            'n_layers': len({b[4] for b in bs}),
            'caption_0': r['captions'][0] if r['captions'] else '',
            'official_verdict': row['official'].get('verdict'),
            'official_status': row['official'].get('status_name'),
            'official_max_score': row['official'].get('max_score'),
            'official_n_unstable': row['official'].get('n_unstable_voxels'),
            'official_seconds': row['official'].get('solver_seconds'),
            'official_error': row['official'].get('error'),
            'tol0_verdict': row['official_tol0'].get('verdict', 'n/a'),
            'tol0_max_score': row['official_tol0'].get('max_score'),
            'patched_verdict': row['patched'].get('verdict'),
            'patched_status': row['patched'].get('status_name'),
            'patched_max_score': row['patched'].get('max_score'),
            'patched_n_unstable': row['patched'].get('n_unstable_voxels'),
            'patched_seconds': row['patched'].get('solver_seconds'),
            'patched_error': row['patched'].get('error'),
            'roundtrip_ok': row['roundtrip_ok'],
            'conn_floating': row['conn_floating'],
            'conn_collisions': row['conn_collisions'],
            'conn_connected': row['conn_connected'],
        }
        rec['agree_official_patched'] = rec['official_verdict'] == rec['patched_verdict']
        rec['agree_official_tol0'] = None  # tol=0 replicate only run on disagreements
        results.append(rec)
        status_audit.append({'structure_id': r['structure_id'], 'impl': 'official',
                             'status': rec['official_status'],
                             'error': rec['official_error']})
        status_audit.append({'structure_id': r['structure_id'], 'impl': 'patched',
                             'status': rec['patched_status'],
                             'error': rec['patched_error']})
        print(f"[{k:3d}/{len(sample)}] {cat:10s} n={len(bs):4d} "
              f"off={rec['official_verdict']:14s}({rec['official_status']}) "
              f"pat={rec['patched_verdict']:14s}({rec['patched_status']}) "
              f"max={rec['official_max_score']}", flush=True)

    with open(os.path.join(OUT, 'reference_200_results.json'), 'w', encoding='utf-8') as f:
        json.dump({'sampling_rule': __doc__, 'allocation': alloc, 'rows': results}, f,
                  ensure_ascii=False, indent=1)
    cols = list(results[0].keys())
    with open(os.path.join(OUT, 'reference_200_results.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for rec in results:
            f.write('\t'.join(str(rec[c]) for c in cols) + '\n')

    # ---- agreement -----------------------------------------------------------
    def rate(a, b):
        n = len(a)
        return round(sum(1 for x, y in zip(a, b) if x == y) / n, 4) if n else None

    pairs = Counter((r['official_verdict'], r['patched_verdict']) for r in results)
    agree = {
        'n': len(results),
        'official_vs_patched': {'agreement': rate([r['official_verdict'] for r in results],
                                                 [r['patched_verdict'] for r in results]),
                                'matrix': {f'{a}|{b}': c for (a, b), c in pairs.items()}},
        'official_vs_tol0': 'not_run_on_all_200 (see t3_disagreements.py) — tol=0 replicate is run only where official and patched differ, plus on all 16 fixtures',
        'by_category': {},
        'by_brick_bucket': {},
        'status_distribution': dict(Counter([r['official_status'] for r in results] +
                                            [r['patched_status'] for r in results])),
        'roundtrip_failures': sum(1 for r in results if not r['roundtrip_ok']),
    }
    for cat in sorted({r['category'] for r in results}):
        sub = [r for r in results if r['category'] == cat]
        agree['by_category'][cat] = {
            'n': len(sub),
            'official_stable': sum(1 for r in sub if r['official_verdict'] == 'STABLE'),
            'patched_stable': sum(1 for r in sub if r['patched_verdict'] == 'STABLE'),
            'agree': rate([r['official_verdict'] for r in sub], [r['patched_verdict'] for r in sub]),
        }
    buckets = [(0, 50), (50, 100), (100, 150), (150, 200), (200, 300), (300, 500)]
    for lo, hi in buckets:
        sub = [r for r in results if lo <= r['n_bricks'] < hi]
        if not sub:
            continue
        agree['by_brick_bucket'][f'{lo}-{hi}'] = {
            'n': len(sub),
            'official_stable': sum(1 for r in sub if r['official_verdict'] == 'STABLE'),
            'patched_stable': sum(1 for r in sub if r['patched_verdict'] == 'STABLE'),
            'agree': rate([r['official_verdict'] for r in sub], [r['patched_verdict'] for r in sub]),
        }
    with open(os.path.join(OUT, 'evaluator_agreement.json'), 'w', encoding='utf-8') as f:
        json.dump(agree, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'solver_status_audit.json'), 'w', encoding='utf-8') as f:
        json.dump({'per_run': status_audit,
                   'counts': dict(Counter(x['status'] for x in status_audit))}, f,
                  ensure_ascii=False, indent=1)

    print('\n', json.dumps(agree, ensure_ascii=False, indent=1), flush=True)

    # ---- discrepancy atlas ---------------------------------------------------
    dis = [r for r in results if not r['agree_official_patched']]
    with open(os.path.join(ATLAS, 'disagreements.txt'), 'w', encoding='utf-8') as f:
        f.write(f'{len(dis)} structures where official and patched disagree\n\n')
        for r in dis:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('disagreements:', len(dis), flush=True)


if __name__ == '__main__':
    main()

