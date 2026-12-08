"""Object-integrity and rejected-candidate analysis (descriptive; P-frozen verdicts untouched).
python integrity.py > integrity.json"""
import json, re, collections
import numpy as np
M = '..'
R = [json.loads(l) for l in open(f'{M}/main_final.jsonl', encoding='utf-8')]
REF = {}
for l in open(f'{M}/ref_main.jsonl', encoding='utf-8-sig'):
    x = json.loads(l); REF[x['structure_id']] = x['arms']['REF']['bricks']
PAT = re.compile(r'(\d+)x(\d+) \((\d+),(\d+),(\d+)\)')


def parse(s):
    return [tuple(map(int, m.groups())) for m in PAT.finditer(s)]


def vox(b):
    h, w, x, y, z = b
    return {(i, j, z) for i in range(x, x + h) for j in range(y, y + w)}


def components(bs):
    V = [vox(b) for b in bs]; n = len(bs); par = list(range(n))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    by_z = collections.defaultdict(list)
    for i, b in enumerate(bs): by_z[b[4]].append(i)
    for i, b in enumerate(bs):
        up = {(p, q, z + 1) for p, q, z in V[i]}
        for j in by_z.get(b[4] + 1, []):
            if up & V[j]: par[f(i)] = f(j)
    c = collections.Counter(f(i) for i in range(n))
    return sorted(c.values(), reverse=True)


ARMS = ['H', 'S', 'G6', 'SG', 'REF']
out = {'integrity': {}}
per = {}
for a in ARMS:
    nc, lf, multi, hgt, nb, grounded_frag = [], [], 0, [], [], 0
    for r in R:
        bs = parse(REF[r['structure_id']] if a == 'REF' else r['arms'][a]['bricks'])
        if not bs: continue
        c = components(bs); nc.append(len(c)); lf.append(c[0] / len(bs)); multi += len(c) > 1
        hgt.append(max(b[4] for b in bs) + 1); nb.append(len(bs))
        per.setdefault(r['structure_id'], {})[a] = {'components': len(c), 'largest_frac': round(c[0] / len(bs), 3), 'height': hgt[-1], 'n': len(bs)}
        if a != 'REF' and len(c) > 1 and r['arms'][a]['phys']['verdict'] == 'STABLE':
            grounded_frag += 1
    out['integrity'][a] = {'structures': len(nc), 'multi_component_share': round(multi / len(nc), 3), 'components_median': float(np.median(nc)),
                           'components_mean': round(float(np.mean(nc)), 2), 'largest_component_frac_mean': round(float(np.mean(lf)), 3),
                           'height_mean': round(float(np.mean(hgt)), 1), 'bricks_mean': round(float(np.mean(nb)), 1),
                           'STABLE_but_multi_component': grounded_frag if a != 'REF' else None}
# height relative to reference, paired
for a in ['H', 'S', 'G6', 'SG']:
    d = [per[s][a]['height'] / per[s]['REF']['height'] for s in per]
    out['integrity'][a]['height_vs_ref_median'] = round(float(np.median(d)), 3)

# rejected candidates in S: reason mix, likelihood, where they would go
rej_reason = collections.Counter(); facts = collections.Counter(); lp_pairs = []
zrel_rej, zrel_acc, inref_rej, inref_acc, inH_rej, inH_acc, laterS = [], [], [], [], [], [], []
for r in R:
    log = r['arms']['S']['log'] or []
    refv = set().union(*[vox(b) for b in parse(REF[r['structure_id']])])
    Hv = set().union(*[vox(b) for b in parse(r['arms']['H']['bricks'])] or [set()])
    Sb = parse(r['arms']['S']['bricks']); Sv = set().union(*[vox(b) for b in Sb] or [set()])
    href = max(b[4] for b in parse(REF[r['structure_id']])) + 1
    for e in log:
        accb = parse(e['acc']) if e['acc'] != 'EOS' else []
        for b, why, lp, cnt in e['rej']:
            rej_reason[why] += cnt
            if why != 'unsupported': continue
            bb = parse(b)
            if not bb: continue
            v = vox(bb[0])
            facts['unsupported_rejections'] += 1
            if accb: lp_pairs.append((lp, e['lp']))
            zrel_rej.append(bb[0][4] / href)
            inref_rej.append(len(v & refv) / len(v)); inH_rej.append(len(v & Hv) / len(v)); laterS.append(len(v & Sv) / len(v))
            if accb:
                av = vox(accb[0]); zrel_acc.append(accb[0][4] / href)
                inref_acc.append(len(av & refv) / len(av)); inH_acc.append(len(av & Hv) / len(av))
out['rejected_candidates_S'] = {
    'reason_counts': dict(rej_reason), 'unsupported_events': facts['unsupported_rejections'],
    'share_rejected_more_likely_than_accepted': round(float(np.mean([a > b for a, b in lp_pairs])), 3),
    'height_rel_ref_median_rejected': round(float(np.median(zrel_rej)), 3), 'height_rel_ref_median_accepted': round(float(np.median(zrel_acc)), 3),
    'overlap_with_reference_voxels_mean_rejected': round(float(np.mean(inref_rej)), 3), 'overlap_with_reference_voxels_mean_accepted': round(float(np.mean(inref_acc)), 3),
    'overlap_with_H_final_mean_rejected': round(float(np.mean(inH_rej)), 3), 'overlap_with_H_final_mean_accepted': round(float(np.mean(inH_acc)), 3),
    'later_filled_in_S_final_mean': round(float(np.mean(laterS)), 3), 'share_never_filled_in_S_final': round(float(np.mean([x == 0 for x in laterS])), 3)}
json.dump(per, open('integrity_per_prompt.json', 'w'), indent=0)
print(json.dumps(out, indent=1))
