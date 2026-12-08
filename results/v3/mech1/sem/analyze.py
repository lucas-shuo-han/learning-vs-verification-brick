"""Unblind + analyse semantic eval. python analyze.py [qwen.jsonl] > analysis_sem.json"""
import json, glob, sys, collections
import numpy as np
from scipy.stats import spearmanr
M = '..'
key = json.load(open('KEY_DO_NOT_SHOW.json')); ctl = json.load(open('controls_KEY.json'))
R = {r['structure_id']: r for r in map(json.loads, open(f'{M}/main_final.jsonl', encoding='utf-8'))}
ARMS = ['H', 'S', 'G6', 'SG', 'REF']; DIM = ['recognizability', 'completeness', 'alignment']


def load(pat):
    d = {}
    for f in glob.glob(pat):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                x = json.loads(l); d[x['id']] = x
    return d


cc = load('claude/b*_cls.jsonl'); cs = load('claude/s*_scores.jsonl')
rev = {'claude': {i: {'cls': cc.get(i, {}).get('cls'), **{d: cs.get(i, {}).get(d) for d in DIM}} for i in key}}
KEEPQ = '--qwen-scores' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
if args:
    q = load(args[0]); rev['qwen'] = {}
    for i in key:
        x = q.get(i)
        if not x: continue
        t = x.get('true') or {}; m = x.get('mismatch') or {}
        rev['qwen'][i] = {'cls': x['cls'], 'mm_align': m.get('alignment'), **({d: t.get(d) for d in DIM} if KEEPQ else {d: None for d in DIM}), '_q': {d: t.get(d) for d in DIM}}


def size(i):
    k = key[i]; r = R[k['sid']]
    return r['n_ref'] if k['arm'] == 'REF' else r['arms'][k['arm']]['n']


def stable(i):
    k = key[i]
    if k['arm'] == 'REF': return None
    a = R[k['sid']]['arms'][k['arm']]; return a['phys']['verdict'] == 'STABLE' and a['end'] == 'eos'


by = {(k['sid'], k['arm']): i for i, k in key.items()}
sids = sorted({k['sid'] for k in key.values()})
out = {'n_items': len(key), 'reviewers': list(rev)}


def val(r, i, d):
    v = rev[r].get(i, {}).get(d)
    if v is None: return None
    if d == 'cls': return float(str(v).lower().strip(' .') == key[i]['label'])
    try: return float(v)
    except Exception: return None


def comb(i, d):
    vs = [v for v in (val(r, i, d) for r in rev) if v is not None]
    return float(np.mean(vs)) if vs else np.nan


def semok(i):
    return float(comb(i, 'recognizability') >= 4 and comb(i, 'alignment') >= 4)


def metric(i, m):
    return semok(i) if m == 'sem_ok' else comb(i, m)


tab = {}
for a in ARMS:
    row = {}
    for r in rev:
        for d in ['cls'] + DIM:
            v = [x for x in (val(r, by[(s, a)], d) for s in sids) if x is not None]
            row[f'{r}.{d}'] = round(float(np.mean(v)), 3) if v else None
    row['sem_ok'] = round(float(np.mean([semok(by[(s, a)]) for s in sids])), 3)
    if a != 'REF':
        st = [stable(by[(s, a)]) for s in sids]
        row['stable'] = round(float(np.mean(st)), 3)
        row['stable_and_semok'] = round(float(np.mean([st[j] and semok(by[(s, a)]) for j, s in enumerate(sids)])), 3)
    row['mean_bricks'] = round(float(np.mean([size(by[(s, a)]) for s in sids])), 1)
    tab[a] = row
out['arm_table'] = tab
rng = np.random.default_rng(0)


def boot(x):
    x = np.array(x, float); x = x[~np.isnan(x)]
    b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(5000)]
    return [round(float(x.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3)]


pc = {}
for a, b in [('S', 'H'), ('G6', 'H'), ('SG', 'H'), ('SG', 'G6'), ('SG', 'S'), ('S', 'G6'), ('H', 'REF'), ('SG', 'REF')]:
    for m in ['cls'] + DIM + ['sem_ok']:
        pc[f'{a}-{b}.{m}'] = boot([metric(by[(s, a)], m) - metric(by[(s, b)], m) for s in sids])
    for r in rev:
        for m in ['cls', 'alignment']:
            pc[f'{a}-{b}.{r}.{m}'] = boot([val(r, by[(s, a)], m) - val(r, by[(s, b)], m) if val(r, by[(s, a)], m) is not None and val(r, by[(s, b)], m) is not None else np.nan for s in sids])
out['paired'] = pc
if 'qwen' in rev:
    ids = [i for i in key if i in rev['qwen']]; ag = {}
    for d in DIM:
        ok = [(val('claude', i, d), rev['qwen'][i]['_q'].get(d)) for i in ids]
        ok = [(p, q) for p, q in ok if p is not None and q is not None]
        ag[d] = {'n': len(ok), 'spearman': round(float(spearmanr(*zip(*ok))[0]), 3), 'exact': round(float(np.mean([p == q for p, q in ok])), 3),
                 'within1': round(float(np.mean([abs(p - q) <= 1 for p, q in ok])), 3), 'mean_claude': round(float(np.mean([p for p, _ in ok])), 2), 'mean_qwen': round(float(np.mean([q for _, q in ok])), 2)}
    ag['cls_agree'] = round(float(np.mean([str(rev['claude'][i]['cls']).lower() == str(rev['qwen'][i]['cls']).lower() for i in ids])), 3)
    out['agreement'] = ag
    mm = [(rev['qwen'][i]['_q'].get('alignment'), rev['qwen'][i]['mm_align']) for i in ids]
    mm = [(t, m) for t, m in mm if t is not None and isinstance(m, (int, float))]
    out['qwen_mismatch_control'] = {'n': len(mm), 'align_true': round(float(np.mean([t for t, _ in mm])), 3), 'align_mismatch': round(float(np.mean([m for _, m in mm])), 3),
                                    'true_gt_mismatch': round(float(np.mean([t > m for t, m in mm])), 3), 'tie': round(float(np.mean([t == m for t, m in mm])), 3)}
cm = [(cs.get(e['src'], {}).get('alignment'), cs.get(e['id'], {}).get('alignment')) for e in ctl]
cm = [(t, m) for t, m in cm if t is not None and m is not None]
out['claude_mismatch_control'] = {'n': len(cm), 'align_true': float(np.mean([t for t, _ in cm])), 'align_mismatch': float(np.mean([m for _, m in cm])),
                                  'true_gt_mismatch': float(np.mean([t > m for t, m in cm])), 'tie': float(np.mean([t == m for t, m in cm]))}
sb = {}
for r in [x for x in rev if x == 'claude' or KEEPQ]:
    for d in ['recognizability', 'alignment']:
        within = []
        for a in ['H', 'S', 'G6', 'SG', 'REF']:
            ok = [(size(by[(s, a)]), val(r, by[(s, a)], d)) for s in sids]; ok = [(p, q) for p, q in ok if q is not None]
            within.append(round(float(spearmanr(*zip(*ok))[0]), 3))
        dx, dy = [], []
        for s in sids:
            for a, b in [('S', 'H'), ('G6', 'H'), ('SG', 'H'), ('SG', 'G6'), ('S', 'G6'), ('SG', 'S')]:
                p, q = val(r, by[(s, a)], d), val(r, by[(s, b)], d)
                if p is None or q is None: continue
                dx.append(np.log(size(by[(s, a)]) / max(1, size(by[(s, b)])))); dy.append(p - q)
        sb[f'{r}.{d}'] = {'within_arm_spearman_size_vs_score[H,S,G6,SG,REF]': within, 'within_prompt_spearman_dlogsize_vs_dscore': round(float(spearmanr(dx, dy)[0]), 3)}
out['size_bias'] = sb
tt = {}
for a in ['H', 'S', 'G6', 'SG']:
    c = collections.Counter(('stable' if stable(by[(s, a)]) else 'unstable') + '&' + ('sem_ok' if semok(by[(s, a)]) else 'sem_bad') for s in sids)
    tt[a] = dict(c)
out['stability_x_semantics'] = tt
# among prompts where H unstable but SG stable: did semantics hold?
fix = [s for s in sids if not stable(by[(s, 'H')]) and stable(by[(s, 'SG')])]
out['H_fail_SG_fixed'] = {'n': len(fix), 'SG_semok': int(sum(semok(by[(s, 'SG')]) for s in fix)), 'H_semok': int(sum(semok(by[(s, 'H')]) for s in fix)),
                          'SG_minus_H_alignment': boot([comb(by[(s, 'SG')], 'alignment') - comb(by[(s, 'H')], 'alignment') for s in fix]) if fix else None}
rows = []
for s in sids:
    for a in ARMS:
        i = by[(s, a)]
        rows.append({'sid': s, 'label': R[s]['label'], 'caption': R[s]['caption'], 'arm': a, 'id': i, 'n': size(i), 'stable': stable(i),
                     **{f'{r}.{d}': rev[r].get(i, {}).get(d) for r in rev for d in ['cls'] + DIM}})
json.dump(rows, open('sem_items_unblinded.json', 'w'), indent=0)
print(json.dumps(out, indent=1))
