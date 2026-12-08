"""Exact statistic on the whole StableText2Brick train/test splits: how often does the per-step support rule veto a
gold (dataset-order, stable) trajectory? Read-only on data; no training."""
import sys, json, collections
sys.path.insert(0, '.'); sys.path.insert(0, 'results/v3/next')
from brickexp.data import load_split
import cf_local_veto as cf
out = {}
for split in ['train', 'test']:
    d = load_split(split); seen = set(); n = viol = br = inv = resc = 0; cat = collections.defaultdict(lambda: [0, 0]); first = []
    for r in d:
        if r['structure_id'] in seen: continue
        seen.add(r['structure_id']); bs = cf.parse(r['bricks'])
        if not bs: continue
        I, g, _ = cf.analyse(bs); k = sum(I)
        n += 1; viol += k > 0; br += len(bs); inv += k; resc += sum(1 for j in range(len(bs)) if I[j] and j in g)
        cat[r['category_id']][0] += 1; cat[r['category_id']][1] += k > 0
        if k: first.append(I.index(True) / len(bs))
    out[split] = {'structures': n, 'structures_vetoed': viol, 'share_vetoed': round(viol / n, 4), 'bricks': br, 'violating_bricks': inv,
                  'share_violating_rescued': round(resc / max(1, inv), 4), 'first_violation_pos_median': round(sorted(first)[len(first) // 2], 3),
                  'by_category_share_vetoed': {str(c): round(v[1] / v[0], 3) for c, v in sorted(cat.items())}}
print(json.dumps(out, indent=1))
