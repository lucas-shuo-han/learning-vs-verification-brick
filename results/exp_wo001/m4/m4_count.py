import json,glob,os,collections
G=json.load(open('gurobi_ablation.json'))
def ok(v): return bool(v.get('ok') if isinstance(v,dict) else v)
agg=collections.defaultdict(lambda: collections.Counter())
for f in sorted(glob.glob('runs/eval_ruleab_*.jsonl')):
    tag=os.path.basename(f)[:-6]; p=tag.split('_'); arm='_'.join(p[3:-1]); ck=p[2]
    for l in open(f,encoding='utf-8'):
        r=json.loads(l); k=f"{tag}|{r['structure_id']}"; v=ok(G[k]) if k in G else None
        c=agg[(ck,arm)]; c['n']+=1; c['valid']+= v is True
        fb=r['fallback_reason'] or 'none'; c['fb_'+fb]+=1; c['valid_fb_'+fb]+= v is True
        c['sup_rej']+=sum(1 for x in r['log'] if x.get('res')=='unsupported'); c['rej']+=r['rejections_used']
print('sample value:',next(iter(G.values())))
for k in sorted(agg): print(k, dict(agg[k]))
