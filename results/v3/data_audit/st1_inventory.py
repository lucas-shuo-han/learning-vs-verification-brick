"""Offline inventory of ST1 (train-prompt) experience: correction pairs, success/fail pairs, near-duplicates."""
import json,re,hashlib,sys,itertools
from collections import Counter,defaultdict
from pathlib import Path
R=Path(__file__).resolve().parents[3];D=Path(__file__).parent;S=R/"results/v2/st1";o=[]
def pr(s):o.append(str(s));print(s,flush=True)
J=lambda p:[json.loads(l) for l in open(p,encoding="utf8") if l.strip()]
exec(re.search(r"CAT = \{.*?\}",open(R/"results/v2/recog/build.py",encoding="utf8").read(),re.S).group(0))
P={r["idx"]:r for r in J(S/"prompts420.jsonl")};lab=lambda i:CAT[P[i]["category_id"]]
runs={s:{r["idx"]:r for r in J(R/f"results/v2/p4/eval_st1_ep5_r32t_s{s}.jsonl")} for s in range(4)};G={s:json.load(open(S/f"round_s{s}/gurobi.json")) for s in range(4)}
acc=J(S/"accepted.jsonl");pr(f"generations {sum(map(len,runs.values()))}; gurobi ok {sum(v['ok'] for g in G.values() for v in g.values())}, not ok {sum(not v['ok'] for g in G.values() for v in g.values())} {dict(Counter(v['failure'] for g in G.values() for v in g.values()))}; conn+eos {sum(r['attempts'][0]['ok'] for q in runs.values() for r in q.values())}")
rej=Counter();steps=[];badok=0;prefix_mis=0
for s,q in runs.items():
    for i,r in q.items():
        pre=[];cur=[]
        for t in r["log"]:
            if t["step"]!=len(pre):prefix_mis+=1
            if t["res"]=="ok":
                if cur:steps.append((s,i,"\n".join(pre),tuple(cur),t["cand"],t["T"]))
                pre.append(t["cand"]);cur=[]
            elif t["res"]!="eos":rej[t["res"]]+=1;cur.append((t["cand"],t["res"]))
            else:cur=[]
        if "\n".join(pre)!=r["attempts"][0]["raw"]:badok+=1
pr(f"rejections {sum(rej.values())} {dict(rej)}; log step mismatches {prefix_mis}; prefix rebuild mismatches vs raw {badok}")
pr(f"recovered steps {len(steps)}; by seed {dict(Counter(x[0] for x in steps))}")
hard={"collision","out_of_bounds","format","dims","truncated"}
cls=lambda x:"hard_only" if all(e in hard for _,e in x[3]) else "unsupported_only" if all(e=="unsupported" for _,e in x[3]) else "mixed"
pr(f"recovered steps by reason mix {dict(Counter(map(cls,steps)))}; last-rejected reason {dict(Counter(x[3][-1][1] for x in steps))}")
U={}
for x in steps:
    for c,e in x[3]:
        if c!=x[4]:U.setdefault((x[1],hashlib.md5(x[2].encode()).hexdigest(),c,x[4]),e)
pr(f"unique (prompt,prefix,rejected,accepted) pairs {len(U)} {dict(Counter(U.values()))}")
fp=defaultdict(set)
for k,e in U.items():fp[e].add(k[:2])
pr("unique (prompt,prefix) contexts by reason "+str({e:len(v) for e,v in fp.items()})+f"; prompts {len({k[0] for k in U})}; hard-reason pairs {sum(e in hard for e in U.values())} over {len({k[0] for k,e in U.items() if e in hard})} prompts, contexts {len({k[:2] for k,e in U.items() if e in hard})}")
hp=Counter(lab(k[0]) for k,e in U.items() if e in hard);pr("hard pairs by class "+str(dict(hp.most_common())))
pp=Counter(k[0] for k,e in U.items() if e in hard);v=sorted(pp.values(),reverse=True);pr(f"hard pairs per prompt: median {v[len(v)//2]}, max {v[0]}, top 10% of prompts hold {sum(v[:max(1,len(v)//10)])/sum(v):.2f}")
# were the accepted bricks in runs whose final structure is Gurobi valid?
ok={(s,i) for s in G for i in runs[s] if G[s].get(str(i),{}).get("ok")};hx=[x for x in steps if cls(x)=="hard_only"];pr(f"hard-only recovered steps inside a Gurobi-valid finished run {sum((x[0],x[1]) in ok for x in hx)}/{len(hx)}; all recovered {sum((x[0],x[1]) in ok for x in steps)}/{len(steps)}")
# b. physical negatives
A={a["idx"]:a["seed"] for a in acc};neg=Counter();prom=set();phys=set();sem=0;sp=set()
for i,s in A.items():
    for t in range(s):
        r=runs[t].get(i)
        if not r:continue
        prom.add(i);g=G[t].get(str(i))
        if g and g["ok"]:sem+=1;sp.add(i)
        else:neg[("gurobi_"+str(g["failure"])) if g else ("unfinished:"+r["end"].split(":")[0] if r["end"]!="eos" else "finished_"+str(r["final_failure"]))]+=1;phys.add(i)
pr(f"accepted {len(acc)} prompts {len(A)} classes {dict(Counter(lab(i) for i in A).most_common())}; first-round {sum(s==0 for s in A.values())}; pairs {sem+sum(neg.values())} over {len(prom)} prompts; physical {sum(neg.values())}/{len(phys)} prompts {dict(neg)}; valid-but-not-recognised {sem}/{len(sp)}")
pure=[i for i in range(420) if any((s,i) in ok for s in runs) and any(i in runs[s] and (s,i) not in ok for s in runs)];fin=[i for i in pure if any(i in runs[s] and (s,i) not in ok and runs[s][i]["end"]=="eos" for s in runs)]
pr(f"physics-only same-prompt mixed outcomes: {len(pure)} prompts; with a FINISHED invalid negative: {len(fin)}; all non-ok reasons {dict(Counter(runs[s][i]['end'].split(':')[0]+'/'+str(runs[s][i]['final_failure']) for s in runs for i in runs[s] if (s,i) not in ok))}")
# c. near duplicates
def vox(t):
    c=set()
    for h,w,x,y,z in (map(int,m) for m in re.findall(r"(\d+)x(\d+) \((\d+),(\d+),(\d+)\)",t)):c|={(a,b,z) for a in range(x,x+h) for b in range(y,y+w)}
    mx,my=min(a for a,_,_ in c),min(b for _,b,_ in c);return {(a-mx,b-my,z) for a,b,z in c}
def rots(c):
    for _ in range(4):
        c={(b,-a,z) for a,b,z in c};mx,my=min(a for a,_,_ in c),min(b for _,b,_ in c);c={(a-mx,b-my,z) for a,b,z in c};yield c
X=[(a["idx"],lab(a["idx"]),vox(a["bricks"])) for a in acc]
iou=lambda a,b:max(len(a&r)/len(a|r) for r in rots(b))
par={x[0]:x[0] for x in X}
def f(a):
    while par[a]!=a:a=par[a]
    return a
for th in(1.0,.9,.8,.7):
    par={x[0]:x[0] for x in X};n=0
    for a,b in itertools.combinations(X,2):
        if a[1]==b[1] and iou(a[2],b[2])>=th:n+=1;par[f(a[0])]=f(b[0])
    cl=defaultdict(set)
    for x in X:cl[x[1]].add(f(x[0]))
    pr(f"near-dup (90-degree rotation, translation, IoU>={th}): pairs {n}; clusters {sum(map(len,cl.values()))}; {({k:len(v) for k,v in cl.items()})}")
ev={json.loads(l)["structure_id"] for n in("eval90","final42") for l in open(R/f"data/splits/{n}.jsonl",encoding="utf8")};T=[json.loads(l) for l in open(R/"data/mix/A.jsonl",encoding="utf8")];ts={r["structure_id"] for r in T};ps={r["structure_id"] for r in P.values()}
pr(f"ST1 prompt ids overlap: E1 data {len(ps&ts)}, eval90+final42 {len(ps&ev)}; E1 data overlap eval {len(ts&ev)}")
sys.path.insert(0,str(R))
from brickexp.data import load_split
te={r["structure_id"]:vox(r["bricks"]) for r in load_split("test") if r["structure_id"] in ev};hs=[max(iou(x[2],v) for v in te.values()) for x in X];pr(f"positives vs eval90+final42 references: IoU>=0.9 {sum(h>=.9 for h in hs)}, >=0.8 {sum(h>=.8 for h in hs)}, max {max(hs):.2f}")
tr={norm:1 for norm in ()};a79={a["idx"]:"\n".join(sorted(a["bricks"].split("\n"))) for a in acc};tset={"\n".join(sorted(r["messages"][-1]["content"].strip().split("\n"))) for r in T};pr(f"positives identical to an E1 training structure: {sum(v in tset for v in a79.values())}; identical to own reference: {sum('\n'.join(sorted(P[i]['ref_bricks'].split('\n')))==v for i,v in a79.items())}")
(D/"st1_inventory.md").write_text("\n".join(o),encoding="utf8")
