"""Counterfactual: would the per-step support rule (brick at z>0 needs a voxel directly below at placement time)
have vetoed trajectories that are globally fine? Uses only existing artifacts (MECH-1 frozen, read-only).
Ground truth here = reference structures in dataset order (all are stable dataset structures) and unconstrained
model trajectories (N, H) with their P-frozen verdicts."""
import json, re, collections, sys
import numpy as np
import os
M = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mech1')
P = re.compile(r'(\d+)x(\d+) \((\d+),(\d+),(\d+)\)')
parse = lambda s: [tuple(map(int, m.groups())) for m in P.finditer(s)]


def vox(b):
    h, w, x, y, z = b
    return [(i, j, z) for i in range(x, x + h) for j in range(y, y + w)]


def analyse(bs):
    """per brick: locally_invalid (no voxel below at placement, z>0); grounded_final (connected to ground in final structure via stud links)."""
    occ = set(); inv = []
    for b in bs:
        v = vox(b)
        inv.append(b[4] > 0 and not any((i, j, z - 1) in occ for i, j, z in v))
        occ.update(v)
    # connectivity in final structure (vertical overlap = stud link)
    owner = {}
    for k, b in enumerate(bs):
        for p in vox(b): owner[p] = k
    adj = collections.defaultdict(set)
    for k, b in enumerate(bs):
        for i, j, z in vox(b):
            for dz in (-1, 1):
                o = owner.get((i, j, z + dz))
                if o is not None and o != k: adj[k].add(o)
    g = {k for k, b in enumerate(bs) if b[4] == 0}; st = list(g)
    while st:
        k = st.pop()
        for o in adj[k]:
            if o not in g: g.add(o); st.append(o)
    # how many steps until rescued (first later brick that links it to ground)? approximate: index of first later brick adjacent
    rescue = []
    for k, b in enumerate(bs):
        if inv[k] and k in g:
            later = [o for o in adj[k] if o > k]
            rescue.append(min(later) - k if later else None)
    return inv, g, rescue


R = [json.loads(l) for l in open(f'{M}/main_final.jsonl', encoding='utf-8')]
REF = {}
for l in open(f'{M}/ref_main.jsonl', encoding='utf-8-sig'):
    x = json.loads(l); REF[x['structure_id']] = x['arms']['REF']['bricks']
out = {}
def main():
  for src in ['REF', 'N', 'H']:
      s_any, s_rescued_all, n_inv, n_inv_rescued, n_b, rescue_lag, ok_struct, ok_with_inv = 0, 0, 0, 0, 0, [], 0, 0
      per_cat = collections.defaultdict(lambda: [0, 0])
      for r in R:
          bs = parse(REF[r['structure_id']] if src == 'REF' else r['arms'][src]['bricks'])
          inv, g, resc = analyse(bs)
          ni = sum(inv); nr = sum(1 for k in range(len(bs)) if inv[k] and k in g)
          n_inv += ni; n_inv_rescued += nr; n_b += len(bs); rescue_lag += [x for x in resc if x is not None]
          s_any += ni > 0
          good = True if src == 'REF' else (r['arms'][src]['phys']['verdict'] == 'STABLE' and r['arms'][src]['end'] == 'eos')
          ok_struct += good; ok_with_inv += good and ni > 0
          per_cat[r['label']][0] += 1; per_cat[r['label']][1] += ni > 0
      out[src] = {'structures': len(R), 'bricks': n_b, 'locally_invalid_bricks': n_inv, 'share_bricks_invalid': round(n_inv / n_b, 4),
                  'locally_invalid_later_grounded': n_inv_rescued, 'share_invalid_rescued': round(n_inv_rescued / max(1, n_inv), 3),
                  'structures_with_any_invalid_step': s_any, 'globally_ok_structures': ok_struct,
                  'globally_ok_but_vetoed_by_rule': ok_with_inv,
                  'rescue_lag_steps_median': float(np.median(rescue_lag)) if rescue_lag else None,
                  'rescue_lag_p90': float(np.percentile(rescue_lag, 90)) if rescue_lag else None,
                  'by_category_structures_with_invalid_step': {k: v[1] for k, v in sorted(per_cat.items())}}
  print(json.dumps(out, indent=1))
if __name__=='__main__': main()
