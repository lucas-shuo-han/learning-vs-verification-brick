"""Supplementary, protocol addendum: margin AUC, per-class rates. Run after analyze_extra.py --calibrate."""
import csv,json
import numpy as np
from pathlib import Path
A=Path(__file__).parent/"analysis";s=open(Path(__file__).parent/"analyze_extra.py",encoding="utf8").read();CATS=eval(s[s.index("CATS = ")+7:s.index("rows =")])
C=json.load(open(A.parent/"clip.json"));D=json.load(open(A/"clip_pred.json"));R=[r for r in csv.DictReader(open(A/"per_sample.tsv",encoding="utf8"),delimiter="\t") if r["exp"]=="m1" and r["S_both"]!=""]
def mg(r):
    c=C.get(r["key"])
    if not c:return -1.
    v=c["scores"];i=CATS.index(r["label"]);return v[i]-max(x for j,x in enumerate(v) if j!=i)
m=np.array([mg(r) for r in R]);y=np.array([int(r["S_both"]) for r in R]);p=np.array([r["prompt"] for r in R])
def auc(m,y):
    a,b=m[y==1],m[y==0];return ((a[:,None]>b).mean()+.5*(a[:,None]==b).mean()) if len(a) and len(b) else np.nan
U=np.unique(p);ix={u:np.where(p==u)[0] for u in U};g=np.random.default_rng(0);b=[]
for _ in range(2000):
    i=np.concatenate([ix[u] for u in g.choice(U,len(U))]);b.append(auc(m[i],y[i]))
o=[f"AUC {auc(m,y):.3f} [{np.nanquantile(b,.025):.3f},{np.nanquantile(b,.975):.3f}] n={len(y)} pos={y.sum()}"]
for c in("ep1","ep5"):
    for B in("0","1","10","50"):
        k=np.array([r["ckpt"]==c and r["budget"]==B for r in R]);o.append(f"{c} B{B}: AUC {auc(m[k],y[k]):.3f}, pos {y[k].sum()}/{k.sum()}")
for L in sorted({r["label"] for r in R}):
    k=[r["label"]==L for r in R];o.append(f"{L}: n {sum(k)}, judged {y[np.array(k)].mean():.3f}, predicted {np.mean([D[r['key']] for r in R if r['label']==L]):.3f}")
print("\n".join(o));(A/"calibration_extra.md").write_text("\n".join(o),encoding="utf8")
