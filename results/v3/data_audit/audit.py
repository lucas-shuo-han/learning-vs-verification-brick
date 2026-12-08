"""Training-data audit, E1. Offline. Targets are decoded from the label tokens the trainer actually sees."""
import json,re,sys,glob,random
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[3];D=Path(__file__).parent;sys.path.insert(0,str(R))
from brickexp.train_sft import tokenize
from brickexp.checker import check,parse
from brickexp.brick_reject import local_check,LINE
from brickexp.data import load_split,bucket_of
exec(re.search(r"CAT = \{.*?\}",open(R/"results/v2/recog/build.py",encoding="utf8").read(),re.S).group(0))
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct");out=[]
def pr(s=""):out.append(str(s));print(s,flush=True)
def replay(text):
    occ=set();v=[];zs=[];L=[l for l in text.split("\n") if l.strip()];cells_all=[]
    for i,l in enumerate(L):
        e,c=local_check(l,occ,True)
        if e:v.append((i,e))
        m=LINE.fullmatch(l.strip())
        if m:
            h,w,x,y,z=map(int,m.groups());c={(a,b,z) for a in range(x,x+h) for b in range(y,y+w)};cells_all.append(c);occ|=c;zs.append(z)
        else:cells_all.append(set());zs.append(None)
    # unsupported bricks: is there anything below / above in the FINAL structure?
    k=Counter()
    for i,e in v:
        if e=="unsupported":
            below=any((a,b,z-1) in occ for a,b,z in cells_all[i]);above=any((a,b,z+1) in occ for a,b,z in cells_all[i]);k["order_only" if below else "hung_from_above" if above else "truly_floating"]+=1
    z=[q for q in zs if q is not None]
    return {"n":len(L),"viol":v,"kind":dict(k),"z_sorted":all(a<=b for a,b in zip(z,z[1:]))}
def summ(name,T,full=False):
    """T: list of (text,class)"""
    rr=[replay(t) for t,_ in T];n=len(T);bad=[r for r in rr if r["viol"]]
    pr(f"{name}: n={n}; sequences with >=1 local violation {len(bad)} ({len(bad)/n:.3f}); first reason {dict(Counter(r['viol'][0][1] for r in bad))}; z-nondecreasing {sum(r['z_sorted'] for r in rr)}")
    import numpy as np
    if bad:
        pr("   first-violation index p10/50/90 "+str(np.quantile([r["viol"][0][0] for r in bad],[.1,.5,.9]).round(1))+"; relative position p10/50/90 "+str(np.quantile([r["viol"][0][0]/r["n"] for r in bad],[.1,.5,.9]).round(2)))
        pr(f"   violating bricks / all bricks {sum(len(r['viol']) for r in rr)}/{sum(r['n'] for r in rr)}; by reason {dict(Counter(e for r in rr for _,e in r['viol']))}; unsupported kinds {dict(sum((Counter(r['kind']) for r in rr),Counter()))}; >=2 violations {sum(len(r['viol'])>1 for r in rr)}, >=33 {sum(len(r['viol'])>32 for r in rr)}")
    return rr
if __name__=="__main__":
    pr("## checker unit tests (connectivity + Gurobi)")
    U=[("single ground brick","2x4 (0,0,0)",None),("stack","2x4 (0,0,0)\n2x4 (0,0,1)",None),("bridge","1x1 (0,0,0)\n1x1 (0,7,0)\n1x8 (0,0,1)",None),("hung from above, balanced","2x2 (0,0,0)\n2x6 (0,0,1)\n1x1 (0,5,0)".replace("1x1 (0,5,0)","1x1 (0,3,0)"),None),
     ("hung brick z=1","2x2 (0,0,0)\n2x2 (0,0,1)\n2x4 (0,0,2)\n1x1 (0,3,1)",None),("overlap","2x4 (0,0,0)\n2x4 (1,1,0)","collision"),("out of grid","2x4 (19,0,0)","out_of_bounds"),("z=20","1x1 (0,0,20)","out_of_bounds"),("bad dims","3x3 (0,0,0)","format"),("prose","hello","format"),("floating","2x4 (0,0,0)\n2x4 (10,10,5)","floating"),
     ("two floating joined","1x1 (0,0,0)\n2x4 (10,10,5)\n2x4 (10,10,6)","unstable"),("heavy cantilever","1x1 (0,0,0)\n"+"\n".join(f"1x8 (0,{0 if z%2 else 0},{z})" for z in range(1,12)),"unstable")]
    for n,t,e in U:
        g=check(t,use_gurobi=True);c=check(t,use_gurobi=False);rp=replay(t)["viol"];pr(f"- {n}: expected {e}, gurobi {g.failure} {'OK' if g.failure==e else 'MISMATCH'}; connectivity {c.failure}; replay {rp}")
    sha=[r for r in map(json.loads,open(R/"data/mix/A.jsonl",encoding="utf8"))];meta={r["structure_id"]:r for r in load_split("train")}
    rows=[];idem=tr=0
    for i,r in enumerate(sha):
        t=tokenize(tok,r["messages"],10**9)
        if len(t["input_ids"])>3072:continue
        target=tok.decode([x for x in t["labels"] if x!=-100]);idem+=target.rstrip().removesuffix("<|im_end|>").rstrip()==r["messages"][-1]["content"].strip();tr+=meta[r["structure_id"]]["bricks"].strip()==r["messages"][-1]["content"].strip()
        rows.append({"i":i,"sid":r["structure_id"],"cls":CAT[meta[r["structure_id"]]["category_id"]],"text":target.rstrip().removesuffix("<|im_end|>").rstrip(),"ends_im_end":target.rstrip().endswith("<|im_end|>")})
    pr(f"\n## targets: rows {len(rows)}; decoded target == file target {idem}; == dataset raw {tr}; ends with <|im_end|> {sum(r['ends_im_end'] for r in rows)}; unique structures {len({r['sid'] for r in rows})}")
    st=Counter();co=Counter()
    for r in rows:
        b,e,_=parse(r["text"],20,True);st["strict_ok" if b else e[:30]]+=1;q=check(r["text"],use_gurobi=False);r["conn"]=q.failure or "ok";co[r["conn"]]+=1;r["nb"]=q.n_bricks;r["bucket"]=bucket_of(q.n_bricks)
    pr(f"strict parse {dict(st)}; connectivity-level check {dict(co)}; buckets {dict(Counter(r['bucket'] for r in rows))}; classes {dict(Counter(r['cls'] for r in rows))}")
    rr=summ("TRAIN 3789",[(r["text"],r["cls"]) for r in rows])
    for r,q in zip(rows,rr):r.update(viol=q["viol"],kind=q["kind"])
    pr("per class: violating share, n | "+"; ".join(f"{c} {sum(bool(r['viol']) for r in rows if r['cls']==c)/sum(r['cls']==c for r in rows):.2f} ({sum(r['cls']==c for r in rows)})" for c in sorted({r['cls'] for r in rows})))
    pr("by bucket: "+"; ".join(f"{b} {sum(bool(r['viol']) for r in rows if r['bucket']==b)}/{sum(r['bucket']==b for r in rows)}" for b in("small","medium","large")))
    json.dump(rows,open(D/"train_rows.json","w"))
    (D/"audit_cheap.md").write_text("\n".join(out),encoding="utf8")
    # model outputs through the identical replay
    pr("\n## same replay on model outputs and eval90 references");T={r["structure_id"]:r for r in load_split("test")}
    ev=[json.loads(l)["structure_id"] for l in open(R/"data/splits/eval90.jsonl",encoding="utf8")]
    refs=summ("eval90 reference",[(T[s]["bricks"].strip(),0) for s in ev]);json.dump({s:{"viol":q["viol"],"kind":q["kind"]} for s,q in zip(ev,refs)},open(D/"eval90_refs.json","w"))
    for ck,n in(("snap_237","ep1"),("snap_1185","ep5")):
        for B in(0,50):
            x=[json.loads(l) for f in sorted(glob.glob(str(R/f"results/v3/eval_m1_{ck}_B{B}_s*.jsonl"))) for l in open(f,encoding="utf8")];summ(f"{n} B{B}",[(r["attempts"][0]["raw"],0) for r in x])
    (D/"audit_cheap.md").write_text("\n".join(out),encoding="utf8")
