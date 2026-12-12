import json,glob,os,collections,random,csv
R='v3/physics_rule_ablation/runs'; OUT='exp_wo001/a1'
G=json.load(open('v3/physics_rule_ablation/gurobi_ablation.json'))
def boot(vals_by_cluster,f,B=2000):
    ks=list(vals_by_cluster); rng=random.Random(0); out=[]
    for _ in range(B):
        s=[vals_by_cluster[rng.choice(ks)] for _ in ks]; out.append(f(s))
    out.sort(); return out[int(.025*B)],out[int(.975*B)]
lines=[]
def P(*a):
    s=' '.join(str(x) for x in a); print(s); lines.append(s)
# ---- A: rollout exposure / recovery
per={}
for arm in ['B50_sup','B50_nosup']:
  for ck in ['ep1','ep5']:
    rows=[]
    for f in sorted(glob.glob(f'{R}/eval_ruleab_{ck}_{arm}_s*.jsonl')):
      tag=os.path.basename(f)[:-6]
      for l in open(f,encoding='utf-8'):
        r=json.loads(l); steps=collections.OrderedDict()
        for x in r['log']:
          if x.get('res')=='eos' or 'cand' not in x: continue
          steps.setdefault(x['step'],[]).append(x)
        ep=[]  # per step episode
        for st,xs in steps.items():
          first=xs[0]['res']; acc=xs[-1]['res']=='ok'
          ep.append(dict(first=first,acc=acc,tries=len(xs),uniq=len({y['cand'] for y in xs}),
                         sup_any=any(y['res']=='unsupported' for y in xs)))
        # last step w/o acceptance is the exhausted one when fallback
        fb=r['fallback_reason']
        rows.append(dict(sid=r['structure_id'],fb=fb,valid=bool(G.get(f"{tag}|{r['structure_id']}",{}).get('ok')),
            nsteps=len(ep),acc_steps=sum(e['acc'] for e in ep),
            first_sup=sum(e['first']=='unsupported' for e in ep),
            sup_eps=[e for e in ep if e['first']=='unsupported'],
            exh_after_sup = (fb in('step_cap','budget_exhausted')) and len(ep)>0 and (not ep[-1]['acc']) and ep[-1]['sup_any'],
            exh=fb in('step_cap','budget_exhausted')))
    per[(arm,ck)]=rows
for arm in ['B50_sup','B50_nosup']:
  P(f'\n## {arm}')
  for ck in ['ep1','ep5']:
    rows=per[(arm,ck)]; n=len(rows)
    checked=sum(r['nsteps'] for r in rows); fs=sum(r['first_sup'] for r in rows)
    eps=[e for r in rows for e in r['sup_eps']]; rec=sum(e['acc'] for e in eps)
    tries=sorted(e['tries'] for e in eps); uniq=[e['uniq'] for e in eps]
    P(f"{ck}: n={n} checked_steps={checked} ({checked/n:.1f}/rollout) first-proposal support-rej per step={fs/max(checked,1):.3f} "
      f"support-episodes/rollout={len(eps)/n:.2f} recovery-after-initial-sup-rej={rec}/{len(eps)}={rec/max(len(eps),1):.3f} "
      f"median tries={tries[len(tries)//2] if tries else 0} mean uniq={sum(uniq)/max(len(uniq),1):.2f} "
      f"exhausted={sum(r['exh'] for r in rows)} exhausted_at_support_step={sum(r['exh_after_sup'] for r in rows)}")
  # bootstrap diffs clustered by prompt (structure id)
  def stats(rows):
    by=collections.defaultdict(list)
    for r in rows: by[r['sid']].append(r)
    return by
  for name,fn in [('first_sup_per_step',lambda rs:(sum(r['first_sup'] for r in rs),sum(r['nsteps'] for r in rs))),
                  ('recovery',lambda rs:(sum(e['acc'] for r in rs for e in r['sup_eps']),sum(len(r['sup_eps']) for r in rs))),
                  ('exhaust_rate',lambda rs:(sum(r['exh'] for r in rs),len(rs)))]:
    b1,b5=stats(per[(arm,'ep1')]),stats(per[(arm,'ep5')]); ks=sorted(set(b1)&set(b5))
    pairs={k:(fn(b1[k]),fn(b5[k])) for k in ks}
    def d(s):
      a=[sum(p[0][0] for p in s),sum(p[0][1] for p in s)]; b=[sum(p[1][0] for p in s),sum(p[1][1] for p in s)]
      return b[0]/max(b[1],1)-a[0]/max(a[1],1)
    pt=d(list(pairs.values())); lo,hi=boot(pairs,d)
    P(f"  ep5-ep1 {name}: {pt:+.3f} [{lo:+.3f},{hi:+.3f}] (prompt-cluster bootstrap, {len(ks)} prompts)")
# ---- B: fixed-prefix compatibility distribution
P('\n## Fixed-prefix: # compatible of 32')
pp=collections.defaultdict(dict)
for r in csv.DictReader(open('exp_wo001/main_analysis/per_prefix.tsv',encoding='utf-8'),delimiter='\t'):
    pp[(r['type'],r['prefix_id'])][r['ckpt']]=round(float(r['rate_compatible'])*32)
bins=[(0,0),(1,3),(4,15),(16,32)]
for t in 'AB':
  for ck in ['237','1185']:
    v=[d[ck] for (tt,_),d in pp.items() if tt==t]
    P(f"{t} {ck}: "+'  '.join(f"{a}-{b}:{sum(a<=x<=b for x in v)/len(v):.3f}" for a,b in bins)+f"  n={len(v)}")
  v=[(d['237'],d['1185']) for (tt,_),d in pp.items() if tt==t]
  P(f"{t} paired: went to 0 from >0: {sum(a>0 and b==0 for a,b in v)}  0->>0: {sum(a==0 and b>0 for a,b in v)}  "
    f"var(q) ep1={sum((a/32)**2 for a,_ in v)/len(v)-(sum(a/32 for a,_ in v)/len(v))**2:.4f} ep5={sum((b/32)**2 for _,b in v)/len(v)-(sum(b/32 for _,b in v)/len(v))**2:.4f}")
open(f'{OUT}/A1_RESULTS.txt','w',encoding='utf-8').write('\n'.join(lines))
