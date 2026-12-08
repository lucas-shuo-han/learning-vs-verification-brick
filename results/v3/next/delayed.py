"""Delayed verification with lag h layers: a brick at layer z must be ground-connected once all bricks of layers <= z+h are placed
(judged on the prefix ending just before the first brick with layer > z+h). h=0 ~ support rule in spirit; h=inf = end-of-sequence check.
False veto on gold / catch on model trajectories."""
import sys, os, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', '..'))
import cf_local_veto as cf
def grounded(bs):
    _, g, _ = cf.analyse(bs); return g
def flags(bs, h):
    final = grounded(bs); bad_early = set()
    zs = [b[4] for b in bs]
    for z in sorted(set(zs)):
        cut = next((i for i, zz in enumerate(zs) if zz > z + h), len(bs))
        g = grounded(bs[:cut])
        for k in range(cut):
            if zs[k] == z and k not in g: bad_early.add(k)
    fv = sum(1 for k in bad_early if k in final); catch = sum(1 for k in bad_early if k not in final)
    return fv, catch, len(bs) - len(final), bool(bad_early)
def score(seqs, h):
    c = collections.Counter()
    for bs in seqs:
        fv, ca, nc, any_ = flags(bs, h); c['false_veto'] += fv; c['catch'] += ca; c['never_conn'] += nc; c['traj_vetoed'] += any_; c['n'] += 1
    return {'traj_veto_rate': round(c['traj_vetoed'] / c['n'], 4), 'false_veto_bricks': c['false_veto'], 'catch_bricks': c['catch'], 'never_connected': c['never_conn']}
if __name__ == '__main__':
    from brickexp.data import load_split
    os.chdir(os.path.join(HERE, '..', '..', '..'))
    seen = set(); gold = []
    for r in load_split('train'):
        if r['structure_id'] not in seen: seen.add(r['structure_id']); gold.append(cf.parse(r['bricks']))
        if len(gold) >= 3000: break
    out = {}
    for h in [0, 1, 2, 3, 5]:
        out[h] = {'gold': score(gold, h), 'H': score([cf.parse(r['arms']['H']['bricks']) for r in cf.R], h), 'N': score([cf.parse(r['arms']['N']['bricks']) for r in cf.R], h)}
        print(h, out[h], flush=True)
    json.dump(out, open(os.path.join(HERE, 'delayed.json'), 'w'), indent=1)
