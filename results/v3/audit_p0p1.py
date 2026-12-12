"""P0 physical audit + P1 failure diagnostics. Offline only; never reads clip.json or judge files."""
import json,glob,re,sys
import numpy as np
from collections import Counter
from pathlib import Path
O=Path(__file__).parent;R=O.parents[1];sys.path.insert(0,str(R))
exec(re.search(r"CAT = \{.*?\}",open(R/"results/v2/recog/build.py",encoding="utf8").read(),re.S).group(0))
from brickexp.data import load_split
lab={r["structure_id"]:CAT[r["category_id"]] for r in load_split("test")}
G=json.load(open(O/"gurobi_v2.json"));out=[]
def pr(s=""):out.append(s);print(s)
rows=[]
for f in sorted(glob.glob(str(O/"eval_m[12]_*.jsonl"))):
    st=Path(f).stem;e,c,B,s=re.match(r"eval_(m[12])_snap_(\d+)_B(\d+)_s(\d)",st).groups()
    for r in map(json.loads,open(f,encoding="utf8")):
        k=f"{st}|{r['structure_id']}";r.update(k=k,e=e,c={"237":"ep1","1185":"ep5"}[c],B=int(B),s=int(s),p=r["structure_id"],lab=lab[r["structure_id"]],g=G[k]["failure"],V=int(G[k]["ok"]));rows.append(r)
def sel(e,c,B):return [r for r in rows if (r["e"],r["c"],r["B"])==(e,c,B)]
pr("## P0 cells");pr("|cell|n|prompts|rows/prompt|valid|invalid|unresolved|missing|");pr("|---|"+"---|"*7)
for e,c,B in sorted({(r["e"],r["c"],r["B"]) for r in rows}):
    x=sel(e,c,B);n=Counter(r["p"] for r in x);v=sum(r["V"] for r in x);u=sum(r["g"]=="timeout" for r in x)
    pr(f"|{e} {c} B{B}|{len(x)}|{len(n)}|{sorted(set(n.values()))}|{v}|{len(x)-v-u}|{u}|{sum(r['g']=='checker_error' for r in x)}|")
P=sorted({r["p"] for r in rows if r["e"]=="m1"});W=np.random.default_rng(20261129).multinomial(len(P),[1/len(P)]*len(P),size=20000)/len(P)
def vec(c,B,fn):
    d={p:[] for p in P}
    for r in sel("m1",c,B):d[r["p"]].append(fn(r))
    return np.array([np.mean(d[p]) for p in P])
def ci(v):b=W@v;return f"{v.mean():+.3f} [{np.quantile(b,.025):+.3f},{np.quantile(b,.975):+.3f}]"
def scen(n,fn):
    g=lambda c,B:vec(c,B,fn)
    pr(f"|{n}|{ci(g('ep5',50)-g('ep1',50))}|{ci(g('ep1',50)-g('ep1',0))}|{ci(g('ep5',50)-g('ep5',0))}|{ci((g('ep5',50)-g('ep5',0))-(g('ep1',50)-g('ep1',0)))}|")
pr("\n## P0 sensitivity (re-implemented bootstrap, numpy, new seed)");pr("|unresolved as|train B50|verif ep1|verif ep5|interaction|");pr("|---|---|---|---|---|")
T=lambda r:r["g"]=="timeout"
scen("all invalid",lambda r:r["V"]);scen("all valid",lambda r:r["V"] or T(r))
# interaction = e5B50-e5B0-e1B50+e1B0 ; extremes
scen("most negative interaction",lambda r:r["V"] or (T(r) and (r["c"],r["B"]) in (("ep5",0),("ep1",50))))
scen("least negative interaction",lambda r:r["V"] or (T(r) and (r["c"],r["B"]) in (("ep5",50),("ep1",0))))
pr("marginal rates: "+"; ".join(f"{c} B{B} {ci(vec(c,B,lambda r:r['V']))}" for c in("ep1","ep5") for B in(0,1,10,50)))
pr("\n## seeds (valid/90, B0 | B50)")
for c in("ep1","ep5"):pr(c+" "+" ; ".join(f"s{s}: {sum(r['V'] for r in sel('m1',c,0) if r['s']==s)} | {sum(r['V'] for r in sel('m1',c,50) if r['s']==s)}" for s in range(3)))
q=lambda a:"/".join(f"{x:.3g}" for x in np.quantile(a,[.1,.25,.5,.75,.9])) if len(a) else "-"
def why(r):return r["fallback_reason"] or "none"
pr("\n## P1 B=50")
for c in("ep1","ep5"):
    x=sel("m1",c,50);pr(f"### {c}");pr("valid by stop reason: "+"; ".join(f"{w}: {sum(r['V'] for r in x if why(r)==w)}/{sum(why(r)==w for r in x)}" for w in("none","step_cap","budget_exhausted")))
    pr("rejections p10/25/50/75/90 "+q([r["rejections_used"] for r in x]));pr("n_bricks (all) "+q([r["n_bricks"] for r in x]))
    y=[r for r in x if r["fallback_step"] is not None]
    pr("fallback position "+q([r["fallback_step"] for r in y]));pr("free lines after fallback "+q([r["n_free_lines"] for r in y]))
    cov=[r["fallback_step"]/max(1,r["fallback_step"]+r["n_free_lines"]) if r["fallback_step"] is not None else 1. for r in x];pr("coverage (all) "+q(cov)+f" mean {np.mean(cov):.3f}")
    pr("bricks by B: "+"; ".join(f"B{B} {q([r['n_bricks'] for r in sel('m1',c,B)])}" for B in(0,1,10,50)));pr("end: "+str(dict(Counter(r["end"] for r in x)))+" gurobi: "+str(dict(Counter(str(r["g"]) for r in x))))
    for w in("step_cap","budget_exhausted"):
        res=Counter();du=[]
        for r in x:
            if why(r)!=w:continue
            L=[t for t in r["log"] if t["res"]!="ok"];res.update(t["res"] for t in L)
            if w=="step_cap" and L:
                last=[t["cand"] for t in L if t["step"]==L[-1]["step"]];du.append(len(set(last)))
        pr(f"{w} rejection reasons {dict(res)}"+(f"; distinct candidates in the terminal stuck step {q(du)}" if du else ""))
for n,fn in(("step_cap",lambda r:why(r)=="step_cap"),("budget_exhausted",lambda r:why(r)=="budget_exhausted"),("none",lambda r:why(r)=="none"),("rejections",lambda r:r["rejections_used"]),("n_bricks",lambda r:r["n_bricks"]),("n_bricks B0 ",None)):
    v=vec("ep5",0,lambda r:r["n_bricks"])-vec("ep1",0,lambda r:r["n_bricks"]) if fn is None else vec("ep5",50,fn)-vec("ep1",50,fn);pr(f"ep5-ep1 {n}: {ci(v)}")
for B in(1,10):
    for c in("ep1","ep5"):pr(f"{c} B{B} stop {dict(Counter(why(r) for r in sel('m1',c,B)))}")
pr("\n## length (tertiles of pooled B50 n_bricks; post-treatment, descriptive)")
t=np.quantile([r["n_bricks"] for c in("ep1","ep5") for r in sel("m1",c,50)],[1/3,2/3]);bn=lambda r:int(r["n_bricks"]>t[0])+int(r["n_bricks"]>t[1]);pr(str(t));h={}
for c in("ep1","ep5"):
    x=sel("m1",c,50);h[c]=[(sum(r["V"] for r in x if bn(r)==i),sum(bn(r)==i for r in x)) for i in range(3)];pr(f"{c} {h[c]}")
pr("ep5 rate reweighted to ep1 lengths: %.3f"%sum(h["ep1"][i][1]/270*h["ep5"][i][0]/h["ep5"][i][1] for i in range(3)))
pr("\n## class (B50 valid/n; same prompts in both checkpoints)")
Ls=sorted({r["lab"] for r in rows if r["e"]=="m1"});gap={}
for L in Ls:
    a,b=[[r for r in sel("m1",c,50) if r["lab"]==L] for c in("ep1","ep5")];gap[L]=sum(r["V"] for r in b)/len(b)-sum(r["V"] for r in a)/len(a);pr(f"{L}: ep1 {sum(r['V'] for r in a)}/{len(a)} ep5 {sum(r['V'] for r in b)}/{len(b)}")
pr(f"classes ep5<ep1: {sum(g<0 for g in gap.values())}, = {sum(g==0 for g in gap.values())}, > {sum(g>0 for g in gap.values())} of {len(Ls)}; macro gap {np.mean(list(gap.values())):+.3f}")
d=vec("ep5",50,lambda r:r["V"])-vec("ep1",50,lambda r:r["V"]);K=np.array([lab[p] for p in P]);pr("leave-one-class-out gap range %.3f..%.3f"%(min(d[K!=L].mean() for L in Ls),max(d[K!=L].mean() for L in Ls)))
(O/"analysis/audit_p0p1.md").write_text("\n".join(out),encoding="utf8")
pr("\n## class concentration (POST-HOC, exploratory)")
big=("car","chair","sofa","table")
for n,m in(("car/chair/sofa/table",np.isin(K,big)),("other 11",~np.isin(K,big))):
    idx=np.where(m)[0];w=np.random.default_rng(1).multinomial(len(idx),[1/len(idx)]*len(idx),size=20000)/len(idx)
    f=lambda v:(lambda b:f"{v[idx].mean():+.3f} [{np.quantile(b,.025):+.3f},{np.quantile(b,.975):+.3f}]")(w@v[idx])
    V=lambda c,B:vec(c,B,lambda r:r["V"]);pr(f"{n} ({len(idx)} prompts): train B50 {f(V('ep5',50)-V('ep1',50))}; interaction {f(V('ep5',50)-V('ep5',0)-V('ep1',50)+V('ep1',0))}; step_cap diff {f(vec('ep5',50,lambda r:why(r)=='step_cap')-vec('ep1',50,lambda r:why(r)=='step_cap'))}")
V=lambda c,B:vec(c,B,lambda r:r["V"]);dd=V('ep5',50)-V('ep5',0)-V('ep1',50)+V('ep1',0);pr("class-macro interaction %.3f"%np.mean([dd[K==L].mean() for L in Ls]))
pr("\n## stop reason by class group: ep1/ep5 none share: "+"; ".join(f"{n}: "+"/".join(f"{sum(why(r)=='none' for r in sel('m1',c,50) if (r['lab'] in big)==t)}/{sum((r['lab'] in big)==t for r in sel('m1',c,50))}" for c in('ep1','ep5')) for n,t in(('big4',True),('other',False))))
(O/"analysis/audit_p0p1.md").write_text("\n".join(out),encoding="utf8")
