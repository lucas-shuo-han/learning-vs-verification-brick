"""EVAL-0 t2b: parallel, resumable reconciliation on 200 reference structures.

Both implementations are MIPs (gp.abs_/gp.max_ general constraints) and a 300-brick
structure can take minutes, so this runs a process pool and appends one JSON line per
structure, skipping rows already present. Restarting the script resumes.

Sampling (deterministic, stratified by category, exactly 200):
  n_c = max(4, round(200 * share_c)) over the 21 ModelNet categories, trimmed/padded
  from the largest categories to reach 200; within a category sorted by structure_id,
  ranks = floor((i + 0.5) * N_c / n_c).  Re-derivable from the dataset alone.
"""
import json
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed

import pyarrow as pa

OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OUT)
ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
BASE = os.path.join(ROOT, 'data', 'hf_cache', 'AvaLovelace___stable_text2_brick')
JSONL = os.path.join(OUT, 'reference_200_raw.jsonl')
TARGET_N = 200
WORKERS = int(os.environ.get('WORKERS', '6'))

CAT = {
    '04379243': 'table', '03001627': 'chair', '02958343': 'car', '04256520': 'sofa',
    '04530566': 'vessel', '02828884': 'bench', '02924116': 'bus', '03467517': 'guitar',
    '02876657': 'bottle', '04468005': 'train', '02871439': 'bookshelf', '03593526': 'jar',
    '03991062': 'pot', '02818832': 'bed', '03797390': 'mug', '03928116': 'piano',
    '04460130': 'tower', '02880940': 'bowl', '02801938': 'basket', '02942699': 'camera',
    '02843684': 'birdhouse',
}


def load_split():
    for dirpath, _d, files in os.walk(BASE):
        for fn in files:
            if fn == 'stable_text2_brick-test.arrow':
                tbl = pa.ipc.open_stream(pa.memory_map(os.path.join(dirpath, fn))).read_all()
                return tbl.select(['structure_id', 'object_id', 'category_id', 'captions',
                                   'bricks']).to_pylist()
    raise SystemExit('test shard not found')


def allocate(counts, total):
    n_all = sum(counts.values())
    alloc = {c: max(4, round(total * n / n_all)) for c, n in counts.items()}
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


def build_sample():
    rows = load_split()
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[CAT.get(r['category_id'], r['category_id'])].append(r)
    for c in by_cat:
        by_cat[c].sort(key=lambda r: r['structure_id'])
    alloc = allocate({c: len(v) for c, v in by_cat.items()}, TARGET_N)
    sample = []
    for cat, n_c in sorted(alloc.items()):
        lst = by_cat[cat]
        N = len(lst)
        seen = set()
        for i in range(n_c):
            rk = min(int((i + 0.5) * N / n_c), N - 1)
            if rk in seen:
                continue
            seen.add(rk)
            sample.append((cat, lst[rk]))
    return sample, alloc


def work(item):
    """Runs in a worker process."""
    idx, cat, structure_id, object_id, category_id, caption, bricks_txt = item
    sys.path.insert(0, OUT)
    from eval0_lib import diagnose_light, parse
    bs = parse(bricks_txt)
    row = diagnose_light(bs)
    o = row['official']
    p = row['patched']
    return {
        'idx': idx, 'structure_id': structure_id, 'object_id': object_id,
        'category': cat, 'category_id': category_id, 'split': 'test',
        'n_bricks': len(bs),
        'height': (max(b[4] for b in bs) + 1) if bs else 0,
        'n_layers': len({b[4] for b in bs}) if bs else 0,
        'caption_0': caption,
        'official_verdict': o.get('verdict'), 'official_status': o.get('status_name'),
        'official_max_score': o.get('max_score'), 'official_n_unstable': o.get('n_unstable_voxels'),
        'official_seconds': o.get('solver_seconds'), 'official_error': o.get('error'),
        'official_vars': o.get('n_vars'), 'official_constr': o.get('n_constr'),
        'patched_verdict': p.get('verdict'), 'patched_status': p.get('status_name'),
        'patched_max_score': p.get('max_score'), 'patched_n_unstable': p.get('n_unstable_voxels'),
        'patched_seconds': p.get('solver_seconds'), 'patched_error': p.get('error'),
        'roundtrip_ok': row['roundtrip_ok'],
        'conn_floating': row['conn_floating'], 'conn_collisions': row['conn_collisions'],
        'conn_connected': row['conn_connected'],
    }


def main():
    sample, alloc = build_sample()
    print('sample', len(sample), 'alloc', json.dumps(alloc, sort_keys=True), flush=True)
    done = set()
    if os.path.exists(JSONL):
        for line in open(JSONL, encoding='utf-8'):
            try:
                done.add(json.loads(line)['structure_id'])
            except Exception:  # noqa: BLE001
                pass
    todo = []
    for i, (cat, r) in enumerate(sample, 1):
        if r['structure_id'] in done:
            continue
        todo.append((i, cat, r['structure_id'], r['object_id'], r['category_id'],
                     r['captions'][0] if r['captions'] else '', r['bricks']))
    print('todo', len(todo), 'done', len(done), 'workers', WORKERS, flush=True)

    with open(JSONL, 'a', encoding='utf-8') as log, ProcessPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(work, t): t for t in todo}
        n = 0
        for fut in as_completed(futs):
            t = futs[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {'idx': t[0], 'structure_id': t[2], 'category': t[1], 'n_bricks': None,
                       'official_verdict': 'INDETERMINATE', 'patched_verdict': 'INDETERMINATE',
                       'official_error': f'worker crash: {type(e).__name__}: {e}'}
            log.write(json.dumps(rec, ensure_ascii=False) + '\n')
            log.flush()
            n += 1
            print(f"[{n}/{len(todo)}] {rec.get('category')} n={rec.get('n_bricks')} "
                  f"off={rec.get('official_verdict')}({rec.get('official_status')}) "
                  f"pat={rec.get('patched_verdict')}({rec.get('patched_status')}) "
                  f"max={rec.get('official_max_score')} {rec.get('official_seconds')}s", flush=True)
    print('done', flush=True)


if __name__ == '__main__':
    main()
