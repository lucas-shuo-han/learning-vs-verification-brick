"""Offline test of a completability-aware replacement for the support rule ("bridgeable" rule).
Support rule S: brick at z>0 must have a voxel directly below at placement.
Bridgeable rule B: additionally accept an unsupported brick if some library brick placed at z+1 could overlap it AND
a voxel at layer z that is already ground-connected (necessary condition for being rescued from above in layer order).
Measured on gold trajectories (train split, dataset order; all stable) and on unconstrained model trajectories (N, H):
  false veto = rule rejects a brick that ends up ground-connected; catch = rule rejects a brick that never gets connected."""
import sys, json, collections, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', '..'))
import cf_local_veto as cf
SIZES = {(1, 1), (1, 2), (1, 4), (1, 6), (1, 8), (2, 2), (2, 4), (2, 6)}
SIZES |= {(b, a) for a, b in SIZES}


def run(bs):
    occ = {}; par = {}
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    GROUND = -1; par[GROUND] = GROUND
    S_rej, B_rej = [], []
    for k, b in enumerate(bs):
        v = cf.vox(b); z = b[4]
        below = {occ[(i, j, z - 1)] for i, j, _ in v if (i, j, z - 1) in occ}
        above = {occ[(i, j, z + 1)] for i, j, _ in v if (i, j, z + 1) in occ}
        unsup = z > 0 and not below
        bridge = False
        if unsup:
            gx = [(p[0], p[1]) for p, o in occ.items() if p[2] == z and f(o) == f(GROUND)]
            for i, j, _ in v:
                for x, y in gx:
                    if any(abs(x - i) + 1 <= a and abs(y - j) + 1 <= c for a, c in SIZES): bridge = True; break
                if bridge: break
        S_rej.append(unsup); B_rej.append(unsup and not bridge)
        par[k] = k
        for p in v: occ[p] = k
        if z == 0: par[f(k)] = f(GROUND)
        for o in below | above: par[f(k)] = f(o)
    final = [f(k) == f(GROUND) for k in range(len(bs))]
    return S_rej, B_rej, final


def score(seqs):
    c = collections.Counter(); traj = collections.Counter()
    for bs in seqs:
        S, B, g = run(bs)
        for s, b, ok in zip(S, B, g):
            c['bricks'] += 1
            c['S_false_veto'] += s and ok; c['B_false_veto'] += b and ok
            c['never_connected'] += not ok; c['S_catch'] += s and not ok; c['B_catch'] += b and not ok
        traj['n'] += 1; traj['S_vetoes_traj'] += any(S); traj['B_vetoes_traj'] += any(B)
    r = dict(c); r.update(traj)
    r['S_false_veto_share_of_vetoes'] = round(c['S_false_veto'] / max(1, c['S_false_veto'] + c['S_catch']), 3)
    r['B_false_veto_share_of_vetoes'] = round(c['B_false_veto'] / max(1, c['B_false_veto'] + c['B_catch']), 3)
    r['S_traj_veto_rate'] = round(traj['S_vetoes_traj'] / traj['n'], 4); r['B_traj_veto_rate'] = round(traj['B_vetoes_traj'] / traj['n'], 4)
    r['B_catch_recall_vs_S'] = round(c['B_catch'] / max(1, c['S_catch']), 3)
    return r


if __name__ == '__main__':
    from brickexp.data import load_split
    os.chdir(os.path.join(HERE, '..', '..', '..'))
    tr = load_split('train'); seen = set(); gold = []
    for r in tr:
        if r['structure_id'] in seen: continue
        seen.add(r['structure_id']); gold.append(cf.parse(r['bricks']))
    out = {'gold_train': score(gold[:8000])}
    for a in ['N', 'H']:
        out[a] = score([cf.parse(r['arms'][a]['bricks']) for r in cf.R])
    print(json.dumps(out, indent=1))
