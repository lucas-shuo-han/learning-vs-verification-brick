"""100 of 3789, proportional stratified by (class, size bucket), largest remainder, seed 20261129; same 30 s harness as gurobi_recheck."""
import json,random,sys
from collections import Counter,defaultdict
from pathlib import Path
D=Path(__file__).parent;sys.path.insert(0,str(D.parent))
from gurobi_recheck import one
if __name__=="__main__":
    rows=json.load(open(D/"train_rows.json"));g=defaultdict(list)
    for r in rows:g[r["cls"],r["bucket"]].append(r)
    q={k:100*len(v)/len(rows) for k,v in g.items()};n={k:int(x) for k,x in q.items()}
    for k in sorted(q,key=lambda k:(n[k]-q[k],k))[:100-sum(n.values())]:n[k]+=1
    rng=random.Random(20261129);S=[r for k in sorted(g) for r in rng.sample(sorted(g[k],key=lambda r:r["sid"]),n[k])];json.dump([r["sid"] for r in S],open(D/"sample100.json","w"));res=[]
    for i,r in enumerate(S):
        x=one(r["text"]);x.update(sid=r["sid"],cls=r["cls"],bucket=r["bucket"],n=r["nb"],viol=bool(r["viol"]));res.append(x);json.dump(res,open(D/"gurobi100.json","w"));
        if i%20==19:print(i+1,Counter(x["failure"] for x in res),flush=True)
    print(len(res),Counter(x["failure"] for x in res),"by local-violation",Counter((x["viol"],x["failure"]) for x in res),"buckets",Counter(x["bucket"] for x in res),"max s",max(x["runtime"] for x in res))
