"""Post-unblinding descriptive checks (NOT pre-specified): CLIP vs judges on same items, valid subset, per-class, duplicates, figures, cases."""
import csv,json,hashlib
import numpy as np
from pathlib import Path
import matplotlib;matplotlib.use("Agg");import matplotlib.pyplot as plt
O=Path(__file__).parent;A=O/"analysis";o=[]
def pr(s):o.append(str(s));print(s)
R=list(csv.DictReader(open(A/"per_sample.tsv",encoding="utf8"),delimiter="\t"))
for r in R:
    r["B"]=int(r["budget"])
    for k in("V","S_clip","S_j1","S_j2","S_both"):r[k]=int(r[k]) if r[k]!="" else None
m=[r for r in R if r["exp"]=="m1"];sl=[r for r in m if r["S_both"] is not None]
pr("same 240 items, both | clip proxy (fitted on these items): semantic, joint")
for c in("ep1","ep5"):
    pr(c+" "+"; ".join(f"B{B} S {sum(r['S_both'] for r in x)}|{sum(r['S_clip'] for r in x)} J {sum(r['S_both']*r['V'] for r in x)}|{sum(r['S_clip']*r['V'] for r in x)}" for B in(0,1,10,50) for x in[[r for r in sl if r["ckpt"]==c and r["B"]==B]]))
for n,x in(("valid",[r for r in sl if r["V"]]),("invalid",[r for r in sl if not r["V"]])):
    pr(f"{n} n={len(x)}: judged+ {sum(r['S_both'] for r in x)}, clip+ {sum(r['S_clip'] for r in x)}, TP {sum(r['S_both']*r['S_clip'] for r in x)}")
x=[r for r in R if r["exp"]=="m2" and r["S_both"] is not None];tp=sum(r['S_both']*r['S_clip'] for r in x);p=sum(r['S_both'] for r in x);q=sum(r['S_clip'] for r in x);pr(f"M2 held-out check n={len(x)}: judged+ {p}, clip+ {q}, TP {tp}, sens {tp}/{p}, spec {len(x)-p-q+tp}/{len(x)-p}")
x=[r for r in sl];a=np.array([r["S_j1"] for r in x]);b=np.array([r["S_j2"] for r in x]);po=(a==b).mean();pe=a.mean()*b.mean()+(1-a.mean())*(1-b.mean());pr(f"judge correctness kappa M1 {(po-pe)/(1-pe):.3f} (raw {po:.3f}); label agree {np.mean([r['j1']==r['j2'] for r in x]):.3f}")
pr("class: ep1 S, ep5 S, ep1 J, ep5 J summed over 4 budgets (clip) / n per ckpt")
for L in sorted({r["label"] for r in m}):
    g=lambda c,f:sum(f(r) for r in m if r["label"]==L and r["ckpt"]==c);pr(f"{L}: {g('ep1',lambda r:r['S_clip'])} {g('ep5',lambda r:r['S_clip'])} {g('ep1',lambda r:r['S_clip']*r['V'])} {g('ep5',lambda r:r['S_clip']*r['V'])} / {g('ep1',lambda r:1)}")
h={}
for e in json.load(open(O/"judge_slice/mapping_DO_NOT_READ.json")):h.setdefault(hashlib.sha256((O/f"judge_slice/b{e['batch']}/{e['blind_id']}.png").read_bytes()).hexdigest(),[]).append(e["key"])
K={r["key"]:r for r in R};d=[v for v in h.values() if len(v)>1];
for j in("j1","j2"):
    s=[(K[v[0]][j]==K[w][j]) for v in d for w in v[1:]];pr(f"{j} identical-image top-1 repeat agreement {sum(s)}/{len(s)}")
def fig(sub,keyf,title,fn,n):
    P=sorted({r["prompt"] for r in sub});W=np.random.default_rng(0).multinomial(len(P),[1/len(P)]*len(P),size=10000)/len(P);f,ax=plt.subplots(figsize=(5.4,4))
    for c,col,dy in(("ep1","#777777",-.14),("ep5","#1f5fa8",.14)):
        for i,B in enumerate((0,1,10,50)):
            v=np.array([np.mean([keyf(r) for r in sub if r["prompt"]==p and r["ckpt"]==c and r["B"]==B]) for p in P]);w=W@v;lo,hi=np.quantile(w,[.025,.975]);ct=sum(keyf(r) for r in sub if r["ckpt"]==c and r["B"]==B)
            ax.errorbar(i+dy,v.mean(),yerr=[[v.mean()-lo],[hi-v.mean()]],fmt="o",color=col,capsize=3,label=c if i==0 else None);ax.annotate(f"{ct}",(i+dy,hi),xytext=(0,4),textcoords="offset points",ha="center",fontsize=8,color=col)
    ax.set_xticks(range(4),["0","1","10","50"]);ax.set_xlabel("Validator budget B");ax.set_ylabel(title);ax.set_ylim(0,ax.get_ylim()[1]*1.08);ax.legend(frameon=False);ax.set_title(f"{n}; labels = raw successes; 95% prompt-bootstrap CI",fontsize=8);f.tight_layout();f.savefig(A/fn,dpi=160);plt.close(f)
N="n=270/cell (90 prompts x 3 seeds)"
fig(m,lambda r:r["V"],"Physical validity (Gurobi)","core1_validity.png",N);fig(m,lambda r:r["S_clip"],"Semantic proxy (calibrated OpenCLIP)","core2_semantic.png",N);fig(m,lambda r:r["V"]*r["S_clip"],"Joint success (OpenCLIP proxy)","core3_joint.png",N)
fig(sl,lambda r:r["S_both"],"Both model judges correct","judge_semantic.png","n=30/cell");fig(sl,lambda r:r["S_both"]*r["V"],"Joint (both model judges)","judge_joint.png","n=30/cell")
f,ax=plt.subplots(2,4,figsize=(14,7.4));import itertools
for i,c in enumerate(("ep1","ep5")):
    for j,(v,s) in enumerate(itertools.product((1,0),(1,0))):
        x=sorted([r for r in sl if r["ckpt"]==c and r["B"]==50 and r["V"]==v and r["S_both"]==s],key=lambda r:r["key"]);ax[i,j].axis("off")
        if x:ax[i,j].imshow(plt.imread(O/"img"/(x[0]["key"].replace("|","__")+".png")));ax[i,j].set_title(f"{c} B50 V={v} S={s} ({len(x)}/30)\ntarget {x[0]['label']}",fontsize=9)
f.tight_layout();f.savefig(A/"cases_B50.png",dpi=110)
(A/"final_checks.md").write_text("\n".join(o),encoding="utf8")
