import json,csv,sys
import numpy as np
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[3];D=Path(__file__).parent;sys.path.insert(0,str(R))
o=[]
def pr(s):o.append(str(s));print(s,flush=True)
from datasets import load_dataset
from brickexp.data import HF_NAME,DEFAULT_CACHE
rows=json.load(open(D/"train_rows.json"));ids={r["sid"] for r in rows}
d=load_dataset(HF_NAME,split="train",cache_dir=str(DEFAULT_CACHE));c=Counter();mx=[];seen=0
ix=[i for i,s in enumerate(d["structure_id"]) if s in ids]
for e in d.select(ix):
    a=np.array(e["stability_scores"]);mx.append(a.max());seen+=1
pr(f"official stability_scores found for {seen}/3789; per-structure max: min {min(mx):.4f} median {np.median(mx):.4f} max {max(mx):.4f}; ==1: {sum(m>=1 for m in mx)}; convention must be checked before use")
refs=json.load(open(D/"eval90_refs.json"));S=list(csv.DictReader(open(R/"results/v3/analysis/per_sample.tsv",encoding="utf8"),delimiter="\t"));m=[r for r in S if r["exp"]=="m1"]
P=sorted(refs);nv=np.array([len(refs[p]["viol"]) for p in P]);cls=np.array([next(r["label"] for r in m if r["prompt"]==p) for p in P])
def vec(c,B,f):
    a={p:[] for p in P}
    for r in m:
        if r["ckpt"]==c and r["budget"]==str(B):a[r["prompt"]].append(f(r))
    return np.array([np.mean(a[p]) for p in P])
V=lambda c,B:vec(c,B,lambda r:int(r["V"]));cap=lambda c:vec(c,50,lambda r:r["fallback"]=="step_cap");no=lambda c:vec(c,50,lambda r:r["fallback"] in("","None"))
def ci(v,k):
    i=np.where(k)[0];g=np.random.default_rng(0);w=g.multinomial(len(i),[1/len(i)]*len(i),size=20000)/len(i);b=w@v[i];return f"{v[i].mean():+.3f} [{np.quantile(b,.025):+.3f},{np.quantile(b,.975):+.3f}]"
t=np.quantile(nv[nv>0],.5)
pr(f"split by eval REFERENCE (exogenous to ep): median violations among incompatible {t}")
for n,k in(("compatible (0)",nv==0),(f"1..{t:.0f}",(nv>0)&(nv<=t)),(f">{t:.0f}",nv>t)):
    pr(f"{n}: prompts {k.sum()}; V B50 ep1 {V('ep1',50)[k].mean():.3f} ep5 {V('ep5',50)[k].mean():.3f}; diff B50 {ci(V('ep5',50)-V('ep1',50),k)}; diff B0 {ci(V('ep5',0)-V('ep1',0),k)}; interaction {ci(V('ep5',50)-V('ep5',0)-V('ep1',50)+V('ep1',0),k)}; step_cap ep1 {cap('ep1')[k].mean():.3f} ep5 {cap('ep5')[k].mean():.3f}; none {no('ep1')[k].mean():.3f} {no('ep5')[k].mean():.3f}")
for n,f in(("train diff B50",V('ep5',50)-V('ep1',50)),("step_cap diff",cap('ep5')-cap('ep1'))):
    k=nv>=0;pr(f"{n} vs compat indicator: difference (incompatible-compatible) {f[nv>0].mean()-f[nv==0].mean():+.3f}; Spearman-like corr with violations {np.corrcoef(np.argsort(np.argsort(nv)),np.argsort(np.argsort(f)))[0,1]:+.3f}")
pr("compatible prompts by class "+str(dict(Counter(cls[nv==0]))))
for ck,n in(("snap_237","ep1"),("snap_1185","ep5")):
    al=tot=0;ex=0
    for s in range(3):
        for r in map(json.loads,open(R/f"results/v3/eval_m1_{ck}_B50_s{s}.jsonl",encoding="utf8")):
            if r["fallback_reason"]!="step_cap":continue
            st=r["log"][-1]["step"];L=[t for t in r["log"] if t["step"]==st and t["res"]!="ok"];tot+=1;al+=all(t["res"]=="unsupported" for t in L)
    pr(f"{n}: terminal stuck steps all 'unsupported' {al}/{tot}")
(D/"q3.md").write_text("\n".join(o),encoding="utf8")
